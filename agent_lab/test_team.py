"""固定回调检查角色之间实际传递的数据。"""

import unittest
from unittest.mock import Mock

from .runtime import Event, Policies
from .team import Assessment, CASES, DISK, Evidence, Header, collaborate, handoff


class TeamTest(unittest.TestCase):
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
