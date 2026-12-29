import unittest
from unittest.mock import Mock

from .joint_diagnosis import Overlap, QueryMatch, play, read_windows
from .runtime import Policies


class JointDiagnosisTests(unittest.TestCase):
    def test_guaranteed_overlap_does_not_prove_containment(self):
        overlap = Mock(return_value=Overlap(1, 10))
        match = Mock(side_effect=[QueryMatch("unrelated"), QueryMatch("possible", -8, -4),
                                  QueryMatch("impossible")])
        policy = Policies(bound_window_overlap=overlap, match_query_span=match)
        self.assertIn("执行过长", play(policy, "joint-match-flow")[-1])
        previous, current, long = match.call_args_list
        self.assertEqual(previous.args[1].attempt, 1)
        self.assertEqual(current.args[1].attempt, 2)
        self.assertEqual(previous.args[1].window, current.args[1].window)
        app, db = long.args
        overlap.assert_called_once_with(app.window, db.window)
        self.assertGreater(db.window.end - db.window.start, app.window.end - app.window.start)

    def test_same_logical_query_cannot_override_attempt(self):
        policy = Policies(match_query_span=Mock(return_value=QueryMatch("possible", -8, -4)))
        with self.assertRaisesRegex(ValueError, "重试"):
            play(policy, "joint-match-retry")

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
