import unittest
from unittest.mock import Mock

from .menu_drift import DEFS, ROOTS, WINDOW, play
from .runtime import Policies


class DriftTests(unittest.TestCase):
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
