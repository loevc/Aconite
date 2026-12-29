import unittest
from unittest.mock import Mock

from .context_checkpoint import checkpoint_edges, play
from .runtime import Policies


class CheckpointTests(unittest.TestCase):
    def test_fetch_limit_rejects_partial_plan(self):
        self.assertIn("归档", play(Policies(), "checkpoint-fetch-demo")[-1])
        plan = Mock(return_value=())
        with self.assertRaisesRegex(ValueError, "超出归档"):
            play(Policies(plan_prefix_fetch=plan), "checkpoint-fetch-limit")
        plan.assert_called_once()

    def test_fetch_flow_keeps_unreadable_local_suffix(self):
        plan = Mock(side_effect=[None, (("analysis", 2, 3), ("tools", 4, 4))])
        recover = Mock(return_value={"tools": 4, "analysis": 3, "report": 2})
        policy = Policies(plan_prefix_fetch=plan, consistent_prefixes=recover)
        self.assertIn("仍缺少", play(policy, "checkpoint-fetch-flow")[-1])
        first, second = plan.call_args_list
        self.assertEqual(first.args[2], {"report": 3})
        self.assertEqual(second.args[2], {"report": 2})
        self.assertEqual(first.args[:2], second.args[:2])
        recover.assert_called_once_with({"tools": 4, "analysis": 3, "report": 3}, second.args[3])

    def test_demo_without_solution(self):
        self.assertIn("落盘", play(Policies(), "checkpoint-demo")[0])
        with self.assertRaisesRegex(ValueError, "LAB-421"):
            play(Policies(), "checkpoint-cascade")

    def test_reject_single_pass_recovery(self):
        recover = Mock(return_value={"tools": 3, "analysis": 1, "report": 3})
        with self.assertRaisesRegex(ValueError, "重新检查报告"):
            play(Policies(consistent_prefixes=recover), "checkpoint-cascade")

    def test_catchup_changes_only_tool_durability(self):
        recover = Mock(side_effect=[{"tools": 3, "analysis": 1, "report": 1},
                                    {"tools": 4, "analysis": 4, "report": 3}])
        lines = play(Policies(consistent_prefixes=recover), "checkpoint-catchup")
        self.assertIn("完整恢复", lines[-1])
        first, second = recover.call_args_list
        self.assertEqual(first.args, ({"tools": 3, "analysis": 4, "report": 3}, checkpoint_edges()))
        self.assertEqual(second.args, ({"tools": 4, "analysis": 4, "report": 3}, checkpoint_edges()))
