import unittest
from unittest.mock import Mock

from .context_checkpoint import checkpoint_edges, play
from .runtime import Policies


class CheckpointTests(unittest.TestCase):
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
