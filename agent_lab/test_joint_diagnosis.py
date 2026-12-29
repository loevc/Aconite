import unittest
from unittest.mock import Mock

from .joint_diagnosis import Overlap, play, read_windows
from .runtime import Policies


class JointDiagnosisTests(unittest.TestCase):
    def test_demo_needs_no_solution(self):
        lines = play(Policies(), "joint-time-demo")
        self.assertIn("[100, 110)", lines[0])
        self.assertIn("[108, 118)", lines[0])
        self.assertIn("同一时钟", lines[-1])

    def test_only_clock_identity_changes(self):
        compare = Mock(side_effect=[Overlap(0, 10), Overlap(2, 2)])
        policy = Policies(bound_window_overlap=compare)
        self.assertIn("0 至 10", play(policy, "joint-time-independent")[0])
        self.assertIn("恰好 2", play(policy, "joint-time-shared")[0])
        first, second = compare.call_args_list
        self.assertEqual(first.args, read_windows())
        pool, db = second.args
        self.assertEqual(pool.clock, db.clock)
        self.assertEqual((db.start, db.end, db.offset_min, db.offset_max), (108, 118, -5, 5))

    def test_nominal_overlap_cannot_replace_uncertainty(self):
        policy = Policies(bound_window_overlap=Mock(return_value=Overlap(2, 2)))
        with self.assertRaisesRegex(ValueError, "完全对齐"):
            play(policy, "joint-time-independent")
