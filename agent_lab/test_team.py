"""固定回调检查角色之间实际传递的数据。"""

import unittest
from unittest.mock import Mock

from .runtime import Event, Policies
from .team import Assessment, CASES, DISK, Delivery, Evidence, Header, collaborate, handoff, receive


class TeamTest(unittest.TestCase):
    def test_redelivery_preserves_original_snapshot(self):
        policy = Policies(share=Mock(return_value=(1, 2, 3)),
                          assess=Mock(return_value=Assessment("supported", (1, 2, 3))),
                          review=Mock(return_value="publish"),
                          delivery=Mock(side_effect=["accept", "duplicate", "conflict"]))
        lines = collaborate(policy, CASES["redelivery"])
        first, second, third = policy.delivery.call_args_list
        self.assertEqual(first.args[0], ())
        self.assertEqual(second.args[0], (first.args[1],))
        self.assertEqual(third.args[0], second.args[0])
        self.assertEqual(first.args[1].refs, (1, 2, 3))
        self.assertNotEqual(third.args[1].body, first.args[1].body)
        self.assertEqual(lines[-1], "投递 3 conflict，收件箱 1 条")

    def test_held_report_never_delivered(self):
        policy = Policies(share=Mock(return_value=()), assess=Mock(return_value=Assessment("incomplete", ())),
                          review=Mock(return_value="hold"), delivery=Mock())
        collaborate(policy, CASES["redelivery"])
        policy.delivery.assert_not_called()

    def test_inbox_rejects_overwrite(self):
        item = Delivery("a", 1, "x", (1,), 1)
        with self.assertRaisesRegex(ValueError, "覆盖"):
            receive(Policies(delivery=Mock(return_value="accept")), (item, item))

    def test_followup_repeats_handoff_and_review_without_renumbering(self):
        policy = Policies(
            share=Mock(side_effect=[(1,), (1, 2), (1, 2, 3)]),
            assess=Mock(side_effect=[Assessment("incomplete", (1,), ("logs", "disk")),
                                     Assessment("incomplete", (1, 2), ("disk",)),
                                     Assessment("supported", (1, 2, 3))]),
            review=Mock(side_effect=["hold", "hold", "publish"]),
            followup=Mock(side_effect=["logs", "disk"]),
        )
        lines = collaborate(policy, CASES["refill"])
        self.assertEqual([call.args[-1] for call in policy.followup.call_args_list], [2, 1])
        self.assertEqual(policy.followup.call_args.args[2], frozenset({"status", "logs"}))
        self.assertEqual(policy.review.call_args.args[1][-1], Evidence(3, DISK[2]))
        self.assertIn("通过复核", lines[-1])

    def test_hidden_log_cannot_be_recollected(self):
        policy = Policies(share=Mock(return_value=(1, 3)),
                          assess=Mock(return_value=Assessment("incomplete", (1, 3), ("logs",))),
                          review=Mock(return_value="hold"), followup=Mock(return_value="logs"))
        with self.assertRaisesRegex(ValueError, "补查请求越界"):
            collaborate(policy, CASES["sealed"])
        self.assertIn("logs", policy.followup.call_args.args[2])

    def test_reject_is_terminal_even_with_budget(self):
        policy = Policies(share=Mock(return_value=(1,)), review=Mock(return_value="reject"),
                          assess=Mock(return_value=Assessment("supported", (2,))), followup=Mock())
        self.assertEqual(collaborate(policy, CASES["refill"])[-1], "复核动作 reject")
        policy.followup.assert_not_called()

    def test_budget_guard_after_one_followup(self):
        policy = Policies(share=Mock(side_effect=[(1,), (1, 2)]),
                          assess=Mock(return_value=Assessment("incomplete", (1,), ("logs", "disk"))),
                          review=Mock(return_value="hold"), followup=Mock(side_effect=["logs", "disk"]))
        with self.assertRaisesRegex(ValueError, "补查请求越界"):
            collaborate(policy, CASES["short"])
        self.assertEqual(policy.followup.call_args.args[-1], 0)

    def test_injected_draft_bypasses_analyst_but_not_review(self):
        policy = Policies(share=Mock(return_value=(1, 3)), assess=Mock(),
                          review=Mock(return_value="reject"))
        case = CASES["forged"]
        lines = collaborate(policy, case)
        policy.assess.assert_not_called()
        policy.review.assert_called_once_with(DISK, (Evidence(1, DISK[0]), Evidence(3, DISK[2])),
                                              case.injected)
        self.assertEqual(lines[-1], "复核动作 reject")
        self.assertNotIn("no space", str(lines))

    def test_only_explicit_publish_outputs_hypothesis(self):
        draft = Assessment("supported", (1, 2, 3))
        for action in ("publish", "hold", "reject"):
            policy = Policies(share=Mock(return_value=draft.refs), assess=Mock(return_value=draft),
                              review=Mock(return_value=action))
            lines = collaborate(policy, CASES["review"])
            self.assertEqual("通过复核的假设" in str(lines), action == "publish")

    def test_unknown_review_fails_closed(self):
        policy = Policies(share=Mock(return_value=(1, 3)), review=Mock(return_value=True))
        with self.assertRaisesRegex(ValueError, "复核动作"):
            collaborate(policy, CASES["forged"])

    def test_analyst_receives_only_shared_data_and_hypothesis(self):
        policy = Policies(share=Mock(return_value=(1, 3)),
                          assess=Mock(return_value=Assessment("incomplete", (1, 3), ("logs",))))
        lines = collaborate(policy, CASES["gap"])
        policy.assess.assert_called_once_with(DISK, (Evidence(1, DISK[0]), Evidence(3, DISK[2])))
        self.assertIn("incomplete", lines[-1])
        self.assertNotIn("no space", str(lines))

    def test_analysis_contract(self):
        policy = Policies(share=Mock(return_value=(1,)), assess=Mock(return_value="supported"))
        with self.assertRaisesRegex(ValueError, "Assessment"):
            collaborate(policy, CASES["support"])

    def test_handoff_keeps_original_indices_and_hides_body(self):
        share = Mock(return_value=(1, 3))
        lines = collaborate(Policies(share=share), CASES["private"])
        share.assert_called_once_with((Header(1, "status", True), Header(2, "logs", False),
                                       Header(3, "disk", True)))
        self.assertEqual(lines, ("采集尝试 3 次", "交接 [1] status stopped", "交接 [3] disk 100%"))

    def test_untrusted_refs_are_rejected(self):
        events = (Event("logs", "secret"), Event("disk", "100%"), Event("status", "stopped"))
        for refs in [(1,), (0,), (4,), (True,), (2, 2), (3, 2), [2], (2.0,)]:
            with self.subTest(refs=refs), self.assertRaises(ValueError):
                handoff(Policies(share=Mock(return_value=refs)), events, frozenset({1}))
