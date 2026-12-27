from dataclasses import replace
import unittest
from unittest.mock import Mock

from .capstone import DRAFT, PRIOR, READING, TICKET, TURN, play
from .partial_logs import ORIGINAL, SWAP
from .session_rollout import Binding, Dispatch, Release, TIMEOUT
from .runtime import Policies


class CapstoneTests(unittest.TestCase):
    def test_recorded_demo_spends_last_attempt(self):
        lines = play(Policies(), "disk-agent-demo")
        self.assertIn("rollback release=8 old@8", lines)
        self.assertIn("req-2 direct ok remaining=0", lines)
        self.assertIn("42%", lines[-1])

    def test_final_attempt_rechecks_history_and_rejects_stale_claim(self):
        def script(budget, decide, invoke, answer):
            self.assertEqual(budget, 1)
            invoke(decide())
            self.assertEqual(decide(), "finish")
            return answer()

        policy = Policies(resume_call=Mock(side_effect=["direct", "finish"]),
                          disk_agent=script, verify_disk=Mock(return_value=None))
        lines = play(policy, "disk-reject")
        policy.resume_call.assert_called_with(ORIGINAL, (TIMEOUT, Dispatch("direct", "ok")))
        policy.verify_disk.assert_called_once_with(TICKET, TURN, (PRIOR, READING), dict(DRAFT, percent=100))
        self.assertIn("draft=rejected", lines)
        self.assertNotIn("100", lines[-1])

    def test_expansion_connects_evaluation_to_model(self):
        def evaluate(batches):
            next(batches)
            next(batches)
            return "expand"

        def script(budget, decide, invoke, answer):
            invoke(decide())
            decide()
            return answer()

        item = replace(READING, call="req-1", tool="mirror")
        policy = Policies(trial_counts=Mock(return_value={}), adjusted_lift=Mock(return_value=None),
                          rollout_gate=evaluate, apply_advice=Mock(return_value=Release(8, 45, 0)),
                          bind_session=Mock(return_value=Binding("s1", "new", 8)),
                          resume_call=Mock(side_effect=["mirror", "finish"]),
                          disk_agent=script, verify_disk=Mock(return_value=item))
        lines = play(policy, "disk-expand")
        self.assertEqual(policy.trial_counts.call_count, 2)
        policy.resume_call.assert_called_with(SWAP, (Dispatch("mirror", "ok"),))
        self.assertIn("来源 mirror，调用 req-1", lines[-1])

    def test_budget_and_exhaustion_are_different(self):
        def script(budget, decide, invoke, answer):
            invoke(decide())
            decide()
            return "budget"

        policy = Policies(disk_agent=script, resume_call=Mock(side_effect=["direct", "mirror"]))
        self.assertIn("额度", play(policy, "disk-budget")[-1])
        policy.resume_call = Mock(side_effect=["direct", "mirror"])
        with self.assertRaisesRegex(ValueError, "停止原因"):
            play(policy, "disk-exhaust")

    def test_cannot_forge_answer_or_repeat_tool(self):
        policy = Policies(disk_agent=lambda b, d, i, a: i(d()), resume_call=Mock(return_value="mirror"))
        with self.assertRaisesRegex(ValueError, "重复"):
            play(policy, "disk-resume")
        policy.disk_agent = lambda b, d, i, a: "伪造的读数"
        with self.assertRaisesRegex(ValueError, "停止原因"):
            play(policy, "disk-wait")

    def test_demo_exposes_stale_value(self):
        self.assertIn("'percent': 100", play(Policies(), "disk-draft-demo")[-1])

    def test_renders_selected_evidence(self):
        hook = Mock(return_value=READING)
        lines = play(Policies(verify_disk=hook), "disk-grounded")
        hook.assert_called_once_with(TICKET, TURN, (PRIOR, READING), DRAFT)
        self.assertIsNot(hook.call_args.args[-1], DRAFT)
        self.assertIn("42%。来源 direct，调用 req-2", lines[0])

    def test_rejection_does_not_quote_draft(self):
        lines = play(Policies(verify_disk=Mock(return_value=None)), "disk-stale")
        self.assertNotIn("100", lines[0])
        self.assertIn("无法确认", lines[0])

    def test_invented_evidence_is_rejected(self):
        policy = Policies(verify_disk=Mock(return_value=replace(READING, percent=88)))
        with self.assertRaisesRegex(ValueError, "实际读数"):
            play(policy, "disk-grounded")
