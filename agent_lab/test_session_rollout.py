import unittest
from unittest.mock import Mock, call

from .runtime import Policies
from .session_rollout import Binding, EXPAND, NEW, Release, START, STOP, play


class SessionRolloutTests(unittest.TestCase):
    def test_offline_session_only_sees_latest_release(self):
        current = Release(9, 25, 8)
        binder = Mock(return_value=Binding("s1", "old", 9))
        policy = Policies(apply_advice=Mock(side_effect=[Release(8, 0, 8), current]),
                          bind_session=binder)
        self.assertEqual(play(policy, "pin-missed"), ("release=9 session=s1 old@9",))
        binder.assert_called_once_with(current, "s1", 10, NEW)

    def test_foreign_binding_not_displayed(self):
        policy = Policies(apply_advice=Mock(return_value=START),
                          bind_session=Mock(return_value=Binding("other", "old", 7)))
        with self.assertRaisesRegex(ValueError, "绑定"):
            play(policy, "pin-fresh")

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
