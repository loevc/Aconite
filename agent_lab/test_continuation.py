from unittest import TestCase
from unittest.mock import Mock

from .continuation import ALL, BIND, BOUND, CURRENT, EMPTY, MAIL, Cursor, play
from .recheck import KNOWN, TOOLS
from .runtime import Policies


class ContinuationTests(TestCase):
    def test_replay_uses_old_prices_and_filter_uses_new_prices(self):
        cursor = Cursor(KNOWN, frozenset({"bind"}), 3, None)
        hook = Mock(return_value=(CURRENT[3],))
        policy = Policies(replay_probes=Mock(return_value=cursor), refresh_probes=hook)
        self.assertEqual(play(policy, "catalog-price"), ("snapshot cost=3",))
        policy.replay_probes.assert_called_once_with(KNOWN, TOOLS, 4, (BIND, EMPTY))
        hook.assert_called_once_with(cursor, CURRENT, ALL)

    def test_catalog_rejects_old_price_and_excess_scope(self):
        cursor = Cursor(KNOWN, frozenset({"bind"}), 3, None)
        for probe in (TOOLS[1], CURRENT[1], CURRENT[3], CURRENT[0]):
            policy = Policies(replay_probes=Mock(return_value=cursor), refresh_probes=Mock(return_value=(probe,)))
            with self.assertRaises(ValueError):
                play(policy, "catalog-closed")

    def test_receipt_replays_original_entries_once(self):
        spent = frozenset({"bind"})
        policy = Policies(replay_probes=Mock(side_effect=[Cursor(KNOWN, spent, 3, BIND),
                          Cursor(KNOWN | BOUND.received, spent, 3, None)]),
                          reconcile_probe=Mock(return_value=BOUND))
        lines = play(policy, "mail-bound")
        policy.reconcile_probe.assert_called_once_with(BIND, MAIL["mail-bound"])
        policy.replay_probes.assert_called_with(KNOWN, TOOLS, 4, (BIND, BOUND))
        self.assertIn("host-match", lines[-1])

    def test_missing_and_conflicting_receipts_never_commit(self):
        cursor = Cursor(KNOWN, frozenset({"bind"}), 3, BIND)
        policy = Policies(replay_probes=Mock(return_value=cursor),
                          reconcile_probe=Mock(side_effect=[None, ValueError("冲突")]))
        self.assertIn("pending=r1", play(policy, "mail-wait")[0])
        with self.assertRaisesRegex(ValueError, "冲突"):
            play(policy, "mail-conflict")
        self.assertEqual(policy.replay_probes.call_count, 2)

    def test_pending_and_empty_have_same_cost(self):
        hook = Mock(side_effect=[Cursor(KNOWN, frozenset({"bind"}), 3, pending) for pending in (BIND, None)])
        policy = Policies(replay_probes=hook)
        self.assertEqual(play(policy, "cursor-open")[0], "balance=3 pending=r1")
        hook.assert_called_with(KNOWN, TOOLS, 4, (BIND,))
        self.assertEqual(play(policy, "cursor-empty")[0], "balance=3 pending=-")
        hook.assert_called_with(KNOWN, TOOLS, 4, (BIND, EMPTY))

    def test_demo_and_invalid_history(self):
        self.assertEqual(len(play(Policies(), "cursor-demo")), 3)
        hook = Mock(side_effect=ValueError("回执不匹配"))
        with self.assertRaisesRegex(ValueError, "回执不匹配"):
            play(Policies(replay_probes=hook), "cursor-bad")
        start, receipt = hook.call_args.args[-1]
        self.assertNotEqual(start.ticket, receipt.ticket)
