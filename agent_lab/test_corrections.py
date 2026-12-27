from unittest import TestCase
from unittest.mock import Mock

from .corrections import ORDER, RULES, SNAPSHOTS, play
from .runtime import Policies


class CorrectionTests(TestCase):
    def test_demo_and_unverified_backup(self):
        self.assertIn("尚未确认主机", play(Policies(), "derive-demo")[-1])
        hook = Mock(return_value=frozenset({"space-alert"}))
        self.assertEqual(play(Policies(derive_claims=hook), "derive-unbound"), ("space-alert",))
        hook.assert_called_once_with(frozenset({"logs-1", "probe-3"}), RULES)

    def test_backup_does_not_reuse_original_citation(self):
        hook = Mock(return_value=frozenset(ORDER))
        lines = play(Policies(derive_claims=hook), "derive-backup")
        self.assertEqual(lines, ORDER)
        hook.assert_called_once_with(SNAPSHOTS["derive-backup"], RULES)
        self.assertNotIn("disk-2", str(lines))
        hook.return_value = frozenset({"disk-2"})
        with self.assertRaises(ValueError):
            play(Policies(derive_claims=hook), "derive-full")
