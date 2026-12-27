import unittest
from unittest.mock import Mock

from .menu_drift import DEFS, ROOTS, WINDOW, play
from .runtime import Policies


class DriftTests(unittest.TestCase):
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
