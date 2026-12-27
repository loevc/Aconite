import unittest
from unittest.mock import Mock

from .partial_logs import ALL, HIT, ORIGINAL, play
from .runtime import Policies


class PartialLogTests(unittest.TestCase):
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
