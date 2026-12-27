import unittest
from fractions import Fraction as F
from unittest.mock import Mock

from .repair_bench import BASE, NEXT, RUNS, Delta, Effect, play
from .runtime import Policies


class BenchTests(unittest.TestCase):
    def test_demo_keeps_both_streams_in_original_order(self):
        lines = play(Policies(), "trials-demo")
        self.assertEqual(len(lines), 8)
        self.assertTrue(lines[0].startswith("base b/1"))
        self.assertTrue(lines[4].startswith("next c/1"))

    def test_pass_duplicates_to_student_policy(self):
        hook = Mock(return_value=((BASE[0], NEXT[2]),))
        lines = play(Policies(pair_trials=hook), "trials-repeat")
        hook.assert_called_once_with(*RUNS["trials-repeat"])
        self.assertEqual(lines, ("b/1 published=False->False calls=1->2",))

    def test_effect_preserves_exact_fractions(self):
        pairs = ((BASE[0], NEXT[2]),)
        effect = Effect(Delta(F(1, 2), F(3, 4)), Delta(F(1, 3), F(2, 3)), ())
        policy = Policies(pair_trials=Mock(return_value=pairs), replay_effect=Mock(return_value=effect))
        self.assertEqual(play(policy, "effect-mixed"),
                         ("replay published=1/2 requests=3/4", "ticket published=1/3 requests=2/3"))
        policy.pair_trials.assert_called_once_with(BASE, NEXT)
        policy.replay_effect.assert_called_once_with(pairs)

    def test_invalid_pairing_stops_scoring(self):
        policy = Policies(pair_trials=Mock(side_effect=ValueError("drift")), replay_effect=Mock())
        with self.assertRaisesRegex(ValueError, "drift"):
            play(policy, "effect-regress")
        policy.replay_effect.assert_not_called()
