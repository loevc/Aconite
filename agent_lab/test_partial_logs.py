from fractions import Fraction
import unittest
from unittest.mock import Mock

from .partial_logs import ALL, Gain, HIT, ORIGINAL, Review, SWAP, play
from .runtime import Policies


class PartialLogTests(unittest.TestCase):
    def test_review_passes_frequencies_without_expansion(self):
        gain = Gain(0, 0, ALL, ALL)
        hook = Mock(return_value=Review(Fraction(0), Fraction(0), "keep"))
        policy = Policies(compatible_states=Mock(return_value=(ALL,)),
                          paired_gain=Mock(return_value=gain), gain_review=hook)
        self.assertEqual(play(policy, "gain-equal"), ("mean=[0,0] threshold=3/10", "recommend=keep"))
        hook.assert_called_once_with(((8, gain), (1, gain), (1, gain)), Fraction(3, 10))
        self.assertEqual(policy.paired_gain.call_count, 3)
        for invocation in policy.paired_gain.call_args_list:
            self.assertEqual(invocation.args[1:3], (("direct",), ORIGINAL))

    def test_incomplete_group_stops_entire_review(self):
        policy = Policies(compatible_states=Mock(side_effect=[(ALL,), ()]),
                          paired_gain=Mock(return_value=Gain(0, 0, ALL, ALL)), gain_review=Mock())
        with self.assertRaisesRegex(ValueError, "日志"):
            play(policy, "gain-swap")
        policy.gain_review.assert_not_called()

    def test_same_possible_states_reach_both_plans(self):
        hook = Mock(return_value=Gain(2, 2, ALL, ALL))
        policy = Policies(compatible_states=Mock(return_value=(ALL,)), paired_gain=hook)
        self.assertEqual(play(policy, "gain-hit")[0], "gain=[2,2]")
        hook.assert_called_once_with((ALL,), ORIGINAL, SWAP, {"mirror": 1, "relay": 2, "direct": 3}, 5)

    def test_invalid_trace_cannot_enter_replay(self):
        policy = Policies(compatible_states=Mock(return_value=()), paired_gain=Mock())
        with self.assertRaisesRegex(ValueError, "日志"):
            play(policy, "gain-hit")
        policy.paired_gain.assert_not_called()

    def test_witness_must_be_compatible(self):
        policy = Policies(compatible_states=Mock(return_value=(ALL,)),
                          paired_gain=Mock(return_value=Gain(1, 2, frozenset(), ALL)))
        with self.assertRaisesRegex(ValueError, "在线集合"):
            play(policy, "gain-hit")

    def test_demo_exposes_only_attempts(self):
        lines = play(Policies(), "partial-demo")
        self.assertEqual(lines[1], "x8 direct=ok")
        self.assertEqual(lines[-1], "x1 direct=timeout mirror=timeout")

    def test_full_inventory_and_observed_prefix_are_distinct(self):
        hook = Mock(return_value=(ALL,))
        self.assertEqual(play(Policies(compatible_states=hook), "partial-hit"),
                         ("online=direct,mirror,relay",))
        hook.assert_called_once_with(ALL, ORIGINAL, HIT)

    def test_invalid_is_not_all_offline(self):
        policy = Policies(compatible_states=Mock(side_effect=[(), (frozenset(),)]))
        self.assertEqual(play(policy, "partial-cut"), ("invalid",))
        self.assertEqual(play(policy, "partial-miss"), ("online=none",))
