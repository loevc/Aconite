import unittest
from unittest.mock import Mock

from .report_verdict import SCENES, play
from .runtime import Policies


class ReportVerdictTests(unittest.TestCase):
    def test_reserved_windows_leave_room_for_replanned_probe(self):
        from .report_verdict import MIRROR, PROBE, RetryResult, StepResult

        def reserve(plan, budget, start, deadline, width, run):
            if start == 10:
                self.assertEqual((plan, budget), ((MIRROR, PROBE), 4))
                result = run(MIRROR, 2, 10, 21, 5)
                return StepResult("ok", result.finding, 2, 21)
            self.assertEqual((plan, budget, start), ((PROBE,), 2, 21))
            result = run(PROBE, 2, 21, 26, 5)
            return StepResult("ok", result.finding, 0, 26)

        def retry(tool, funds, retries, start, cutoff, width, exchange):
            if tool == MIRROR:
                self.assertFalse(exchange(1, 10, 15).matched)
                return RetryResult("ok", exchange(2, 16, 21).outcome, 0, (10, 16))
            return RetryResult("ok", exchange(1, 21, 26).outcome, 0, (21,))

        planner = Mock(side_effect=[(MIRROR.name, PROBE.name), (PROBE.name,)])
        judge = Mock(side_effect=[("symptom", (1,)), ("symptom", (1,)), ("supported", (3, 2))])
        reconcile = Mock(side_effect=[None, MIRROR.target, PROBE.target])
        policy = Policies(reserve_evidence=reserve, retry_evidence=retry, plan_evidence=planner,
                          weigh_reports=judge, reconcile_evidence=reconcile)
        lines = play(policy, "trace-reserve-flow")
        self.assertIn("全局余额 0，当前时刻 26", lines[-2])
        self.assertEqual(planner.call_args.args[-1], 2)
        self.assertNotIn(MIRROR, planner.call_args.args[-2])
        self.assertEqual(judge.call_args.args[1][1:], (MIRROR.target, PROBE.target))
        self.assertEqual(len({c.args[0] for c in reconcile.call_args_list}), 3)

    def test_reservation_rejects_spending_the_tail_allowance(self):
        def overspend(plan, budget, start, deadline, width, run):
            run(plan[0], budget, start, deadline, width)

        retry = Mock()
        for case in ("short", "budget", "time", "retry"):
            with self.assertRaisesRegex(ValueError, "预留"):
                play(Policies(reserve_evidence=overspend, retry_evidence=retry), "trace-reserve-" + case)
        retry.assert_not_called()

    def test_short_plan_cannot_start(self):
        from .report_verdict import StepResult

        retry = Mock()
        policy = Policies(reserve_evidence=Mock(return_value=StepResult("deadline", None, 4, 10)),
                          retry_evidence=retry)
        self.assertIn("全局余额 4", play(policy, "trace-reserve-short")[0])
        retry.assert_not_called()

    def test_matched_window_differentiates_absence_from_withdrawal(self):
        from dataclasses import replace
        from .report_verdict import AttemptResult, FIRST, MIRROR, WITHDRAWN, inspect_window

        def inspect(*batch):
            return inspect_window(Mock(return_value=None), "job-1", MIRROR, 10, 15, batch)

        self.assertEqual(inspect(WITHDRAWN), AttemptResult(True, None))
        self.assertTrue(inspect(replace(WITHDRAWN, arrived=10)).matched)
        self.assertEqual(inspect(replace(FIRST, arrived=9), replace(FIRST, arrived=15),
                                 replace(FIRST, tool="other"), replace(FIRST, attempt="old")),
                         AttemptResult(False, None))
        with self.assertRaisesRegex(ValueError, "没有匹配"):
            inspect_window(Mock(return_value=FIRST.finding), "job-1", MIRROR, 10, 15, ())

    def test_retry_scene_gives_each_attempt_a_fresh_identity(self):
        from .report_verdict import MIRROR, RetryResult, SECOND

        def script(tool, budget, retries, start, deadline, width, exchange):
            self.assertEqual((tool, budget, retries, start, deadline, width), (MIRROR, 3, 2, 10, 30, 5))
            self.assertFalse(exchange(1, 10, 15).matched)
            reply = exchange(2, 16, 21)
            self.assertTrue(reply.matched)
            return RetryResult("ok", reply.outcome, 1, (10, 16))

        reconcile = Mock(side_effect=[None, SECOND.finding])
        lines = play(Policies(retry_evidence=script, reconcile_evidence=reconcile), "trace-retry-recover")
        first, second = reconcile.call_args_list
        self.assertEqual(first.args[:4], ("job-1", MIRROR, 10, 15))
        self.assertEqual(second.args[:4], ("job-2", MIRROR, 16, 21))
        self.assertEqual(second.args[4][0].attempt, "job-1")
        self.assertIn("实际证据 pass", lines[-1])

    def test_retry_scene_rejects_extra_or_mistimed_attempts(self):
        def extra(tool, budget, retries, start, deadline, width, exchange):
            exchange(1, 10, 15)
            exchange(2, 15, 20)

        for suffix in ("budget", "deadline", "withdraw", "conflict", "recover"):
            policy = Policies(retry_evidence=extra, reconcile_evidence=Mock(return_value=None))
            with self.assertRaisesRegex(ValueError, "退避间隔"):
                play(policy, "trace-retry-" + suffix)

    def test_execution_scenes_replan_from_receipts(self):
        from .report_verdict import AUDIT, GATEWAY, MIRROR, PROBE, RUNS, Investigation

        pair = (MIRROR.name, PROBE.name)
        plans = {"confirm": [pair, (PROBE.name,)], "pass": [pair, ()], "timeout": [pair, ()],
                 "fallback": [pair, (AUDIT.name, GATEWAY.name), (GATEWAY.name,)]}
        for suffix, proposed in plans.items():
            case = "trace-run-" + suffix
            _, script, final = RUNS[case]
            symptom = ("symptom", (1,))
            planner = Mock(side_effect=proposed)
            judge = Mock(side_effect=[symptom] * len(script) + [final])

            def replay(trace, facts, options, budget, weigh, plan, execute):
                for i, (check, receipt) in enumerate(script):
                    self.assertEqual(weigh(trace, facts), symptom)
                    self.assertEqual(plan(trace, "symptom", facts, options, budget), proposed[i])
                    if receipt is None:
                        with self.assertRaises(TimeoutError):
                            execute(check)
                    else:
                        self.assertEqual(execute(check), receipt)
                        facts += (receipt,)
                    budget -= check.cost
                    options = tuple(item for item in options if item != check)
                self.assertEqual(weigh(trace, facts), final)
                if suffix in ("pass", "timeout"):
                    self.assertEqual(plan(trace, "symptom", facts, options, budget), ())
                return Investigation(final, facts, tuple(c.name for c, _ in script), budget)

            lines = play(Policies(run_evidence=replay, weigh_reports=judge, plan_evidence=planner), case)
            self.assertIn("剩余预算 " + ("2" if suffix in ("pass", "timeout") else "0"), lines[-1])
            self.assertEqual(planner.call_count, len(proposed))
            if suffix in ("confirm", "pass"):
                reconcile = Mock(side_effect=[receipt for _, receipt in script])
                policy = Policies(run_evidence=replay, weigh_reports=Mock(side_effect=[symptom] * len(script) + [final]),
                                  plan_evidence=Mock(side_effect=proposed), reconcile_evidence=reconcile)
                scene = "trace-reply-flow" if suffix == "confirm" else "trace-reply-stop"
                self.assertEqual(play(policy, scene), lines)
                calls = reconcile.call_args_list
                self.assertEqual(calls[0].args[:4], ("job-1", MIRROR, 10, 15))
                self.assertEqual(calls[0].args[4][0].arrived, 15 if suffix == "confirm" else 13)
                self.assertEqual(len(calls), len(script))
                if suffix == "confirm":
                    self.assertEqual(calls[1].args[:4], ("job-2", PROBE, 20, 25))
                    self.assertEqual(calls[1].args[4][0].attempt, "job-1")

    def test_reply_scenes_distinguish_conflict_from_absence(self):
        from .report_verdict import CORRECTED, FIRST

        for suffix, answer, text in (("conflict", "conflict", "暂停归因"), ("withdraw", None, "没有可用证据"),
                                     ("foreign", None, "没有可用证据"), ("reorder", CORRECTED.finding, "pass"),
                                     ("deadline", FIRST.finding, "rule")):
            policy = Policies(reconcile_evidence=Mock(return_value=answer))
            self.assertIn(text, play(policy, "trace-reply-" + suffix)[0])
        with self.assertRaisesRegex(ValueError, "最高修订号"):
            play(Policies(reconcile_evidence=Mock(return_value=FIRST.finding)), "trace-reply-withdraw")

    def test_wrong_revision_cannot_enter_evidence_history(self):
        from .report_verdict import FIRST, MIRROR

        def run(trace, facts, options, budget, weigh, plan, execute):
            execute(MIRROR)

        judge = Mock()
        policy = Policies(run_evidence=run, plan_evidence=Mock(), weigh_reports=judge,
                          reconcile_evidence=Mock(return_value=FIRST.finding))
        with self.assertRaisesRegex(ValueError, "本轮实际证据"):
            play(policy, "trace-reply-stop")
        judge.assert_not_called()

    def test_stale_plan_tail_is_rejected_after_timeout(self):
        from .report_verdict import MIRROR, PROBE

        def stale(trace, facts, options, budget, weigh, plan, execute):
            with self.assertRaises(TimeoutError):
                execute(MIRROR)
            execute(PROBE)

        with self.assertRaisesRegex(ValueError, "多余"):
            play(Policies(run_evidence=stale, plan_evidence=Mock(), weigh_reports=Mock()), "trace-run-timeout")

    def test_planner_keeps_actual_observation_separate_from_target(self):
        from .report_verdict import Finding, PROBE

        weigh = Mock(side_effect=[("symptom", (3,)), ("conflict", (1, 4))])
        plan = Mock(return_value=("probe-log",))
        lines = play(Policies(weigh_reports=weigh, plan_evidence=plan), "trace-plan-flow")
        first, second = weigh.call_args_list
        self.assertEqual(plan.call_args.args[:3], ("t7", "symptom", first.args[1]))
        self.assertEqual(second.args[1][:-1], first.args[1])
        self.assertNotEqual(second.args[1][-1], PROBE.target)
        self.assertEqual(second.args[1][-1], Finding("t7", "probe", "pass"))
        self.assertIn("2/3", lines[1])
        self.assertIn("矛盾", lines[-1])

    def test_invalid_plan_never_requests_second_verdict(self):
        for selected in (("restricted",), ("restart",), ("gateway-log", "gateway-rules"), ["probe-log"]):
            weigh = Mock(return_value=("symptom", (3,)))
            with self.assertRaisesRegex(ValueError, "最优组合"):
                play(Policies(weigh_reports=weigh, plan_evidence=Mock(return_value=selected)), "trace-plan-flow")
            weigh.assert_called_once()

    def test_standalone_plans_show_cost_only_for_complete_plans(self):
        for case, choice, expected in (("pair", ("gateway-rules", "probe-log"), "3/3"),
                                       ("reuse", ("probe-log",), "2/2"),
                                       ("tight", (), "不安排"), ("restrict", (), "不安排"), ("stop", (), "不安排")):
            lines = play(Policies(plan_evidence=Mock(return_value=choice)), "trace-plan-" + case)
            self.assertIn(expected, lines[-1])

    def run_scene(self, case, result):
        reports, _ = SCENES[case]
        verdict = Mock(return_value=result)

        def accept(db, ticket, body, now):
            self.assertTrue(db.in_transaction)
            db.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)",
                       (ticket.recipient, *ticket.key, ticket.mark.delivery, 4, 2, 2, body))
            return "accepted"

        def read(db, recipient, key, now):
            self.assertTrue(db.in_transaction)
            self.assertEqual(now, 13)
            row = db.execute("SELECT body FROM received WHERE menu_id=? AND message_id=?", key).fetchone()
            if case == "trace-proof-revoked" and key[1] == "C":
                return None
            return row[0]

        def verify(claims, sources, load):
            for claim in claims:
                page = load(sources[claim.key])
                if page is None:
                    return None
                self.assertEqual(page.split("\n")[1], claim.quote)
            return (2,) * len(claims)

        policy = Policies(accept_read=accept, open_read=read, verify_lines=verify, weigh_reports=verdict)
        lines = play(policy, case)
        if case == "trace-proof-revoked":
            verdict.assert_not_called()
        else:
            verdict.assert_called_once_with("t7", tuple(r.finding for r in reports))
        return lines

    def test_only_selected_evidence_is_displayed(self):
        for case, aliases in (("trace-proof-flow", "BC"), ("trace-proof-copy", "A"), ("trace-proof-old", ""),
                              ("trace-proof-symptom", "A"), ("trace-proof-conflict", "BE")):
            with self.subTest(case=case):
                lines = self.run_scene(case, SCENES[case][1])
                self.assertEqual([line[:9] for line in lines[1:-1]], [f"[{a} 第 2 行]" for a in aliases])
                self.assertIn("未执行重启", lines[-1])

    def test_revoked_source_prevents_verdict(self):
        self.assertEqual(self.run_scene("trace-proof-revoked", None), ("当前证据不足，无法核实这组引用。",))

    def test_unsupported_or_malformed_verdict_cannot_reach_answer(self):
        for case, result in (("trace-proof-symptom", ("symptom", (True,))),
                             ("trace-proof-conflict", ("supported", (3, 2))),
                             ("trace-proof-copy", ("supported", (1, 2)))):
            with self.assertRaises(ValueError):
                self.run_scene(case, result)
