import unittest
from unittest.mock import Mock, call

from .runtime import Policies
from .session_rollout import EXPAND, Release, START, STOP, play


class SessionRolloutTests(unittest.TestCase):
    def test_demo_exposes_delivery_order(self):
        lines = play(Policies(), "release-demo")
        self.assertEqual(lines[1:3], (f"received={STOP}", f"received={EXPAND}"))

    def test_replayed_expansion_receives_updated_state(self):
        after = Release(8, 45, 0)
        hook = Mock(side_effect=[after, after])
        policy = Policies(apply_advice=hook)
        self.assertEqual(play(policy, "release-copy"), ("revision=8 new=45% floor=0",))
        self.assertEqual(hook.call_args_list, [call(START, EXPAND), call(after, EXPAND)])

    def test_missing_hook(self):
        with self.assertRaisesRegex(ValueError, "196"):
            play(Policies(), "release-hold")
