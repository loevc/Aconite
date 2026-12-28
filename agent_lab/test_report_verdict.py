import unittest
from unittest.mock import Mock

from .report_verdict import SCENES, play
from .runtime import Policies


class ReportVerdictTests(unittest.TestCase):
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
