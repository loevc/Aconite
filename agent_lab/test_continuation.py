from unittest import TestCase
from unittest.mock import Mock

from .continuation import ALL, BIND, BOUND, CURRENT, EMPTY, MAIL, Cursor, play
from .recheck import KNOWN, TOOLS
from .runtime import Policies


class ContinuationTests(TestCase):
    def test_empty_catalog_never_falls_back_to_old_tools(self):
        spent = frozenset({"bind"})
        waiting = Cursor(KNOWN, spent, 3, BIND)
        ready = Cursor(KNOWN, spent, 3, None)

        def resumed(cursor, settle, select, proceed):
            self.assertEqual(settle(cursor), ready)
            self.assertEqual(select(ready), ())
            return proceed(KNOWN, (), 3)

        def stopped(facts, available, budget, propose, invoke):
            self.assertEqual(available, ())
            self.assertIsNone(propose(facts, available, budget))
            return facts

        policy = Policies(resume_probes=resumed, replay_probes=Mock(side_effect=[waiting, ready]),
                          reconcile_probe=Mock(return_value=EMPTY), refresh_probes=Mock(return_value=()),
                          recheck_loop=stopped, residual_needs=Mock(return_value=()), cover_path=Mock(return_value=None))
        self.assertEqual(play(policy, "resume-expensive"), ("依据不足，仍需复核。",))
        policy.cover_path.assert_called_once_with((), (), 3)

    def test_resume_hands_filtered_catalog_to_recheck_loop(self):
        spent = frozenset({"bind"})
        waiting = Cursor(KNOWN, spent, 3, BIND)
        ready = Cursor(KNOWN, spent, 3, None)
        tools = (CURRENT[3],)

        def resumed(cursor, settle, select, proceed):
            self.assertEqual(settle(cursor), ready)
            self.assertEqual(select(ready), tools)
            return proceed(KNOWN, tools, 3)

        def loop(facts, available, budget, propose, invoke):
            self.assertEqual((facts, available, budget), (KNOWN, tools, 3))
            self.assertEqual(propose(facts, available, budget), ("snapshot",))
            observed = invoke("snapshot")
            self.assertEqual(propose(facts | observed, (), 0), ())
            return facts | observed

        policy = Policies(resume_probes=resumed, replay_probes=Mock(side_effect=[waiting, ready]),
                          reconcile_probe=Mock(return_value=EMPTY), refresh_probes=Mock(return_value=tools),
                          recheck_loop=loop, residual_needs=Mock(side_effect=[(frozenset({"disk-4"}),),
                                                                             (frozenset(),)]),
                          cover_path=Mock(side_effect=[("snapshot",), ()]))
        lines = play(policy, "resume-snapshot")
        self.assertEqual(lines[0], "snapshot received=disk-4,logs-1 balance=0")
        self.assertIn("disk-4, logs-1", lines[1])

    def test_pending_receipt_prevents_tool_selection(self):
        def wait(cursor, settle, select, proceed):
            self.assertEqual(settle(cursor), cursor)

        policy = Policies(resume_probes=wait, replay_probes=Mock(return_value=Cursor(KNOWN, frozenset({"bind"}), 3, BIND)),
                          reconcile_probe=Mock(return_value=None), refresh_probes=Mock(), recheck_loop=Mock())
        self.assertEqual(play(policy, "resume-waiting"), ("waiting r1",))
        policy.refresh_probes.assert_not_called()
        policy.recheck_loop.assert_not_called()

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
