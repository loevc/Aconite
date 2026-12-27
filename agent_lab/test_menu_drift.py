import unittest
from unittest.mock import Mock

from .menu_drift import DEFS, ROOTS, WINDOW, play
from .runtime import Policies


class DriftTests(unittest.TestCase):
    def test_only_new_batch_reaches_samples(self):
        def script(start, limit, propose):
            self.assertEqual((start, limit), (0, 2))
            propose(0)
            return propose(1)[2]

        policy = Policies(schema_drift=Mock(return_value=()), refresh_turn=script,
                          screen_calls=Mock(side_effect=["refresh", "execute"]))
        self.assertEqual(play(policy, "refresh-ok"),
                         ("v0 -> v1 refresh", "v1 -> v1 execute", "c disk=100%"))

    def test_stale_dispatch_is_blocked(self):
        policy = Policies(schema_drift=Mock(return_value=()), screen_calls=Mock(return_value="refresh"),
                          refresh_turn=lambda start, limit, propose: propose(start)[2])
        with self.assertRaisesRegex(ValueError, "未通过"):
            play(policy, "refresh-busy")

    def test_no_more_proposals_after_denial(self):
        def script(start, limit, propose):
            propose(0)
            propose(1)

        policy = Policies(schema_drift=Mock(return_value=()), refresh_turn=script,
                          screen_calls=Mock(return_value="reject"))
        with self.assertRaisesRegex(ValueError, "越界"):
            play(policy, "refresh-denied")

    def test_revocation_is_separate_from_inventory(self):
        hook = Mock(return_value="reject")
        policy = Policies(schema_drift=Mock(return_value=("logs",)), screen_calls=hook)
        self.assertEqual(play(policy, "screen-revoked"), ("reject",))
        calls, published, current, grants, changed = hook.call_args.args
        self.assertEqual(tuple(c.tool for c in calls), ("logs", "status"))
        self.assertEqual(published, current)
        self.assertEqual(current - grants, {"status"})
        self.assertEqual(changed, {"logs"})

    def test_invalid_verdict_stops_playback(self):
        policy = Policies(schema_drift=Mock(return_value=()), screen_calls=Mock(return_value=True))
        with self.assertRaisesRegex(ValueError, "未知"):
            play(policy, "screen-removed")

    def test_demo_needs_no_hook(self):
        self.assertIn("秒", play(Policies(), "drift-demo")[-1])
        with self.assertRaisesRegex(ValueError, "172"):
            play(Policies(), "drift-window")

    def test_snapshots_are_isolated(self):
        hook = Mock(return_value=("logs", "snapshot"))
        self.assertEqual(play(Policies(schema_drift=hook), "drift-window"),
                         ("affected=logs,snapshot",))
        hook.assert_called_once_with(ROOTS, DEFS, WINDOW)
        for arg, original in zip(hook.call_args.args, (ROOTS, DEFS, WINDOW)):
            self.assertIsNot(arg, original)

    def test_missing_definition_passes_through(self):
        hook = Mock(return_value=())
        self.assertEqual(play(Policies(schema_drift=hook), "drift-missing"), ("affected=none",))
        self.assertNotIn("volume", hook.call_args.args[2])
