import unittest
from unittest.mock import Mock

from .memory_forget import FOREIGN, HISTORIES, LANGUAGE, LIN, MIXED, TABLE
from .memory_lookup import PAGES, play
from .runtime import Policies


class LookupTests(unittest.TestCase):
    def test_restart_uses_new_history_and_reduced_allowance(self):
        def scripted(budget, prepare, commit):
            first, pages = prepare(4)
            self.assertEqual(pages, 1)
            self.assertFalse(commit(first))
            second, pages = prepare(3)
            self.assertEqual(pages, 3)
            return commit(second)

        def pages(ranked, limit, budget, fetch, choose):
            first = fetch(ranked[0])
            if budget == 4:
                return choose(first), 1
            return choose(first + fetch(ranked[2])), 3

        policy = Policies(lookup_budget=scripted, snapshot_lookup=lambda db, scan: scan(),
                          refill_hits=pages, load_hits=Mock(side_effect=[(MIXED,), (MIXED,), (TABLE, LANGUAGE)]),
                          memory_heads=Mock(return_value={}), memory_hits=Mock(side_effect=[("summary-v1",), ("lang",)]))
        self.assertEqual(play(policy, "lookup-retry"), ("revision=0 pages=1 left=3", "stale 0->1",
                         "revision=1 pages=3 left=0", "attached revision=1", "用中文回答"))
        self.assertEqual([len(c.args[1]) for c in policy.memory_heads.call_args_list], [3, 4])

    def test_no_query_when_budget_is_zero(self):
        policy = Policies(lookup_budget=Mock(return_value=False), snapshot_lookup=Mock())
        self.assertEqual(play(policy, "lookup-skip"), ("不附加偏好",))
        policy.snapshot_lookup.assert_not_called()

    def test_guard_blocks_budget_reset(self):
        policy = Policies(lookup_budget=lambda budget, prepare, commit: prepare(budget + 1),
                          snapshot_lookup=Mock())
        with self.assertRaisesRegex(ValueError, "剩余页数"):
            play(policy, "lookup-retry")
        policy.snapshot_lookup.assert_not_called()

    def test_unpinned_reader_observes_committed_eviction(self):
        before, during, after = play(Policies(), "lookup-wal-demo")
        self.assertIn("'lang'", before)
        self.assertNotIn("'lang'", during)
        self.assertNotIn("'lang'", after)

    def test_outer_transaction_remains_visible_until_caller_releases_it(self):
        def script(db, scan):
            self.assertTrue(db.in_transaction)
            self.assertEqual(db.execute("PRAGMA journal_mode").fetchone(), ("wal",))
            return scan()

        before, during, after = play(Policies(snapshot_lookup=script), "lookup-outer")
        self.assertEqual(before.split("=")[1], during.split("=")[1])
        self.assertNotIn("'lang'", after)

    def test_reader_cannot_end_caller_transaction(self):
        def broken(db, scan):
            db.rollback()
            return scan()

        with self.assertRaisesRegex(ValueError, "事务归属"):
            play(Policies(snapshot_lookup=broken), "lookup-outer")

    def test_demo_exposes_distinct_orders(self):
        ranked, stored = play(Policies(), "lookup-demo")
        self.assertTrue(ranked.startswith("ranked=('summary-v1'"))
        self.assertTrue(stored.startswith("stored=('lang'"))

    def test_only_metadata_passes_to_query(self):
        def script(db, owner, keys):
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            self.assertEqual((owner, keys), (LIN, PAGES["lookup-missing"]))
            return (LANGUAGE,)

        self.assertEqual(play(Policies(load_hits=script), "lookup-missing"), ("lang language@1",))

    def test_wrong_owner_is_blocked(self):
        with self.assertRaisesRegex(ValueError, "越界"):
            play(Policies(load_hits=Mock(return_value=(FOREIGN,))), "lookup-order")

    def test_refill_uses_authoritative_changes_despite_old_sqlite_index(self):
        def script(pages, limit, budget, fetch, choose):
            self.assertEqual((limit, budget), (1, 3))
            first = fetch(pages[0])
            self.assertEqual(choose(first), ())
            return choose(first + fetch(pages[2])), 3

        policy = Policies(refill_hits=script, load_hits=Mock(side_effect=[(MIXED,), (TABLE, LANGUAGE)]),
                          memory_heads=Mock(return_value={}), memory_hits=Mock(side_effect=[(), ("lang",)]))
        self.assertEqual(play(policy, "refill-late"), ("pages=3/3 selected=lang",))
        policy.memory_heads.assert_called_with(LIN, HISTORIES["forget-late"])
        self.assertEqual(policy.memory_hits.call_args.args[2], (MIXED, TABLE, LANGUAGE))

    def test_budget_overrun_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "预算"):
            play(Policies(refill_hits=Mock(return_value=((), 3))), "refill-short")

    def test_unfunded_lookup_is_blocked_before_sql(self):
        policy = Policies(refill_hits=lambda pages, limit, budget, fetch, choose: fetch(pages[2]), load_hits=Mock())
        with self.assertRaisesRegex(ValueError, "预算外"):
            play(policy, "refill-short")
        policy.load_hits.assert_not_called()
