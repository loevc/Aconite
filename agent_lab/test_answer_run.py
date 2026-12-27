import unittest
from fractions import Fraction
from unittest.mock import Mock

from .answer_run import ONLY_STATUS, ROOM, Delivery, play, render
from .citation_repair import GOOD, HIDDEN, Issue, WRONG
from .model_events import PAIR, Proposal
from .tool_receipts import CALLS, FAST, LOG_CITE, SLOW, STATUS_CITE, STATUS_ONLY, Message, Outcome
from .repair_bench import Sensitivity
from .runtime import Policies


def budget_policy(count, robust=True):
    evidence = Sensitivity(Fraction(1, 2), Fraction(3, 8) if robust else Fraction(0), ("a",), robust)
    return Policies(pair_trials=Mock(), replay_effect=Mock(), repair_sensitivity=Mock(return_value=evidence),
                    repair_allowance=Mock(return_value=count))


class AnswerRunTests(unittest.TestCase):
    def scripted(self, count):
        policy = budget_policy(count)
        policy.event_blocks = Mock(return_value=PAIR)
        policy.assemble_calls = Mock(return_value=(Proposal("r2", "logs", '{"service":"api"}'),
                                                   Proposal("r1", "status", '{"service":"api"}')))
        policy.admit_proposals = Mock(return_value=CALLS)
        policy.settle_receipts = Mock(return_value=(Outcome("r2", "ok", SLOW.text), Outcome("r1", "ok", FAST.text)))
        policy.pack_receipts = Mock(return_value=(Message("r2", "ok", SLOW.text), STATUS_ONLY[1]))
        policy.citation_issues = Mock(side_effect=[(Issue("r2", "missing"), Issue("r1", "missing")),
                                                    (Issue("r1", "content"),), ()])
        policy.verify_digest = Mock(return_value=(LOG_CITE, STATUS_CITE))
        policy.patch_citations = Mock(side_effect=[(LOG_CITE, WRONG), (LOG_CITE, STATUS_CITE)])
        policy.repair_action = Mock(side_effect=["retry", "retry", "publish"])
        policy.delivery_plan = Mock(return_value=Delivery("partial", (("r1", "quote"),)))
        return policy

    def test_revoke_after_successful_revision(self):
        policy = self.scripted(2)
        lines = play(policy, "answer-revoke")
        self.assertEqual(lines[-2:], ("部分", "r1 引用「运行中」"))
        self.assertNotIn("超时", str(lines))
        self.assertEqual(policy.patch_citations.call_count, 2)
        policy.delivery_plan.assert_called_once_with((("r2", "ok"), ("r1", "ok")), True, ONLY_STATUS)
        self.assertEqual(policy.verify_digest.call_args.args[0], policy.pack_receipts.return_value)

    def test_unverified_draft_never_reaches_fallback(self):
        policy = self.scripted(0)
        policy.repair_action = Mock(return_value="fallback")
        policy.delivery_plan.return_value = Delivery("partial", (("r1", "raw"),))
        lines = play(policy, "answer-local")
        self.assertNotIn("超时", str(lines))
        self.assertEqual(lines[-1], "r1 工具原文「运行中」")
        policy.patch_citations.assert_not_called()

    def test_deadline_skips_repair_and_rendering(self):
        policy = self.scripted(None)
        self.assertEqual(play(policy, "answer-deadline"), ("deadline",))
        policy.repair_action.assert_not_called()
        policy.delivery_plan.assert_not_called()

    def test_omitted_body_never_appears_in_rendering(self):
        policy = self.scripted(2)
        policy.pack_receipts.return_value = STATUS_ONLY
        policy.patch_citations.side_effect = [(HIDDEN, WRONG), GOOD]
        policy.verify_digest.return_value = GOOD
        policy.delivery_plan.return_value = Delivery("partial", (("r2", "omitted"), ("r1", "quote")))
        lines = play(policy, "answer-small")
        self.assertEqual(lines[-2:], ("r2 正文未提供", "r1 引用「运行中」"))
        self.assertEqual(policy.verify_digest.call_args.args[0], STATUS_ONLY)
        self.assertNotIn("超时", str(lines))

    def test_renderer_blocks_scope_and_mode_violations(self):
        for items in ((("r2", "raw"), ("r1", "raw")), (("r1", "quote"),), (("r1", "timeout"),)):
            with self.assertRaises(ValueError):
                render(Delivery("partial", items), STATUS_ONLY, None, ONLY_STATUS)

    def test_demo_discloses_log_in_first_example_only(self):
        lines = play(Policies(), "answer-demo")
        self.assertEqual(str(lines).count("连接超时"), 1)
        self.assertEqual(lines[-2:], ("部分", "r1 引用「运行中」"))

    def test_actual_cost_is_separate_from_evaluation_price(self):
        policy = budget_policy(2)
        self.assertEqual(play(policy, "allowance-wide"), ("max_revisions=2",))
        policy.repair_allowance.assert_called_once_with(policy.repair_sensitivity.return_value, ROOM)
        self.assertEqual(policy.repair_sensitivity.call_args.args[1], Fraction(1, 4))

    def test_runtime_rejects_unfunded_attempts(self):
        for scenario, count in (("short", 2), ("low", 1), ("stop", 0), ("wide", True), ("thin", 2)):
            with self.assertRaisesRegex(ValueError, "额度"):
                play(budget_policy(count, scenario != "thin"), f"allowance-{scenario}")
