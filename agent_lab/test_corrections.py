from unittest import TestCase
from unittest.mock import Mock

from .corrections import ALL_FACTS, ORDER, RULES, SNAPSHOTS, play
from .runtime import Policies


class CorrectionTests(TestCase):
    def test_explicit_alternatives_rechecked_against_snapshot(self):
        groups = (frozenset({"disk-2"}), frozenset({"probe-3", "host-match"}))
        policy = Policies(derive_claims=Mock(return_value=frozenset({"disk-full"})),
                          minimal_supports=Mock(return_value=groups))
        self.assertEqual(play(policy, "proof-disk"), ("disk-2", "host-match + probe-3"))
        self.assertEqual(policy.minimal_supports.call_args.args[0], ALL_FACTS)
        self.assertEqual(policy.derive_claims.call_count, 2)
        policy.derive_claims.assert_called_with(groups[1], RULES)

    def test_foreign_or_irrelevant_evidence_rejected(self):
        policy = Policies(derive_claims=Mock(return_value=frozenset({"space-alert"})),
                          minimal_supports=Mock(return_value=(frozenset({"disk-2"}),)))
        with self.assertRaisesRegex(ValueError, "快照"):
            play(policy, "proof-missing")
        policy.derive_claims.assert_not_called()
        policy.minimal_supports.return_value = (frozenset({"logs-1"}),)
        with self.assertRaisesRegex(ValueError, "无法支持"):
            play(policy, "proof-suspect")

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
