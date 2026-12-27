import unittest
from unittest.mock import Mock

from .rollout import Count, LOG, ROSTER, play
from .runtime import Policies


class RolloutTests(unittest.TestCase):
    def test_demo_reproduces_reversal(self):
        self.assertEqual(play(Policies(), "mix-demo"), (
            "old/easy=2/2", "old/hard=2/8", "old/all=4/10",
            "new/easy=7/8", "new/hard=0/2", "new/all=7/10"))

    def test_target_weights_are_independent_of_sample_counts(self):
        counts = {("easy", "old"): Count(2, 2)}
        policy = Policies(trial_counts=Mock(return_value=counts), adjusted_lift=Mock(return_value=None))
        self.assertEqual(play(policy, "mix-hard"), ("insufficient",))
        roster, log, deadline = policy.trial_counts.call_args.args
        self.assertEqual((len(set(a.ticket for a in roster)), len(log), deadline), (20, 20, 10))
        policy.adjusted_lift.assert_called_once_with(counts, {"easy": 1, "hard": 3}, 2)

    def test_demo_shows_cross_arm_fallback(self):
        lines = play(Policies(), "trial-demo")
        self.assertIn("b easy assigned=new", lines)
        self.assertIn("b served=old success=True at=10", lines)

    def test_unfiltered_receipts_reach_student(self):
        hook = Mock(return_value={("easy", "new"): Count(0, 2)})
        self.assertEqual(play(Policies(trial_counts=hook), "trial-open"), ("easy/new=0/2",))
        hook.assert_called_once_with(ROSTER, LOG, 9)

    def test_missing_hook_names_lesson(self):
        with self.assertRaisesRegex(ValueError, "193"):
            play(Policies(), "trial-close")
