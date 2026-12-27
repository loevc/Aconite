from unittest import TestCase
from unittest.mock import Mock

from .corrections import ALL_FACTS, ORDER, ORIGINAL, RULES, SNAPSHOTS, Revision, play
from .runtime import Policies


class CorrectionTests(TestCase):
    def test_replaced_sources_reach_rendered_followup(self):
        backup = frozenset({"host-match", "probe-3"})
        log = frozenset({"logs-1"})
        groups = [(backup,), (log,), (backup | log,)]
        rows = (Revision("disk-full", "recite", backup), Revision("space-alert", "keep", log),
                Revision("suspect", "recite", backup | log))
        policy = Policies(derive_claims=Mock(return_value=frozenset(ORDER)),
                          minimal_supports=Mock(side_effect=groups), revise_claims=Mock(return_value=rows))
        lines = play(policy, "follow-recite")
        self.assertEqual(len(lines), 3)
        self.assertIn("更新依据", lines[0])
        self.assertNotIn("disk-2", str(lines))
        self.assertIn("[host-match, logs-1, probe-3]", lines[-1])
        self.assertEqual(policy.revise_claims.call_args.args[1]["suspect"], ORIGINAL)

    def test_withdrawal_removes_invalid_citations_and_marks_uncertainty(self):
        log = frozenset({"logs-1"})
        rows = (Revision("disk-full", "withdraw", frozenset()), Revision("space-alert", "keep", log),
                Revision("suspect", "withdraw", frozenset()))
        policy = Policies(derive_claims=Mock(return_value=frozenset({"space-alert"})),
                          minimal_supports=Mock(side_effect=[(), (log,), ()] * 2),
                          revise_claims=Mock(return_value=rows))
        lines = play(policy, "follow-withdraw")
        self.assertEqual(sum(s.startswith("撤回") for s in lines), 2)
        self.assertIn("不足以判断", lines[-1])
        policy.revise_claims.return_value = (*rows[:2], Revision("suspect", "keep", ORIGINAL))
        with self.assertRaisesRegex(ValueError, "失效"):
            play(policy, "follow-withdraw")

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
