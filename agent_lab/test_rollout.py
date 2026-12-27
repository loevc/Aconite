from fractions import Fraction
import unittest
from unittest.mock import Mock

from .rollout import Count, Lift, LOG, ROSTER, play
from .runtime import Policies


class RolloutTests(unittest.TestCase):
    def test_monitor_does_not_materialize_remaining_batches(self):
        def read_one(batches):
            self.assertIsNone(next(batches))
            return "hold"

        policy = Policies(trial_counts=Mock(return_value={}), adjusted_lift=Mock(return_value=None),
                          rollout_gate=read_one)
        self.assertEqual(play(policy, "rollout-break"), ("batch=1 insufficient", "recommend=hold"))
        policy.trial_counts.assert_called_once()

    def test_replayed_tickets_are_disjoint_and_segment_values_visible(self):
        def read_two(batches):
            next(batches)
            next(batches)
            return "rollback"

        lift = Lift(Fraction(3, 8), (("easy", Fraction(1)), ("hard", Fraction(-1, 4))))
        policy = Policies(trial_counts=Mock(return_value={}), rollout_gate=read_two,
                          adjusted_lift=Mock(side_effect=[None, lift]))
        self.assertEqual(play(policy, "rollout-harm")[-2:],
                         ("batch=2 adjusted=3/8 easy=1 hard=-1/4", "recommend=rollback"))
        first, second = policy.trial_counts.call_args_list
        self.assertTrue({a.ticket for a in first.args[0]}.isdisjoint(a.ticket for a in second.args[0]))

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
