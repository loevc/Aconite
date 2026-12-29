import unittest
from unittest.mock import Mock

from .runtime import Policies
from .token_stream import UsageUpdate
from .usage_ledger import ESTIMATE, FINAL, OWNER, BalanceIssue, balance_scene, post_scene


class UsageLedgerTests(unittest.TestCase):
    def test_offset_is_invisible_in_global_sum(self):
        def offset(db):
            self.assertEqual(db.execute("SELECT sum(held) FROM wallets").fetchone(), (60,))
            self.assertEqual(db.execute("SELECT sum(held) FROM stream_usage").fetchone(), (60,))
            return BalanceIssue("乙", "held", None, -5), BalanceIssue(OWNER, "held", None, 5)

        self.assertEqual(len(balance_scene(Policies(audit_usage=offset), "trace-balance-offset")), 2)
        def global_only(db):
            db.execute("SELECT sum(held) FROM wallets").fetchone()
            return ()

        with self.assertRaisesRegex(ValueError, "方向"):
            balance_scene(Policies(audit_usage=global_only), "trace-balance-offset")

    def test_orphan_and_final_hold_can_coexist(self):
        def orphan(db):
            self.assertEqual(db.execute("SELECT owner FROM wallets").fetchall(), [(OWNER,)])
            self.assertEqual(db.execute("SELECT held FROM stream_usage WHERE final=1 ORDER BY held").fetchall(),
                             [(10,), (40,)])
            return (BalanceIssue("乙", "orphan", "gen-7", 0),
                    BalanceIssue("乙", "final_hold", "gen-7", 40),
                    BalanceIssue(OWNER, "final_hold", "gen-7", 10))

        self.assertEqual(len(balance_scene(Policies(audit_usage=orphan), "trace-balance-orphan")), 3)

    def test_balance_guard_and_posting_sequence(self):
        def excessive(db):
            for _ in range(3):
                db.execute("SELECT 1")
            return ()

        with self.assertRaisesRegex(ValueError, "两条查询"):
            balance_scene(Policies(audit_usage=excessive), "trace-balance-offset")

        def post(db, owner, incoming, reconcile):
            self.assertEqual(reconcile(ESTIMATE, incoming), UsageUpdate(FINAL, 5, 5))
            db.execute("UPDATE wallets SET available=55, held=10, spent=35 WHERE owner=?", (owner,))
            db.execute("""UPDATE stream_usage SET charged=35, held=0, released=5, final=1
                          WHERE owner=? AND request='gen-7'""", (owner,))
            return "applied"

        def inspect(db):
            self.assertEqual(db.execute("SELECT spent FROM wallets WHERE owner=?", (OWNER,)).fetchone(),
                             (next(amounts),))
            return next(reports)

        amounts = iter((30, 35, 30))
        reports = iter(((), (), (BalanceIssue(OWNER, "spent", None, -5),)))
        self.assertIn("-5", balance_scene(Policies(post_usage=post, audit_usage=inspect), "trace-balance-flow")[0])

    def test_fixed_replay_and_interruption(self):
        def scripted(db, owner, incoming, reconcile):
            self.assertTrue(db.in_transaction)
            self.assertEqual(owner, OWNER)
            current = next(records)
            update = reconcile(current, incoming)
            if current == FINAL:
                self.assertEqual(update, UsageUpdate(FINAL, 0, 0))
                return "unchanged"
            self.assertEqual(update, UsageUpdate(FINAL, 5, 5))
            db.execute("UPDATE wallets SET available=55, held=10, spent=35 WHERE owner=?", (OWNER,))
            db.execute("""UPDATE stream_usage SET charged=35, held=0, released=5, final=1
                          WHERE owner=? AND request='gen-7'""", (OWNER,))
            return "applied"

        for case in ("replay", "flow", "rollback"):
            with self.subTest(case=case):
                records = iter((ESTIMATE, FINAL, FINAL))
                reconcile = Mock(side_effect=[UsageUpdate(FINAL, 5, 5), UsageUpdate(FINAL, 0, 0),
                                              UsageUpdate(FINAL, 0, 0)])
                policy = Policies(post_usage=scripted, reconcile_usage=reconcile)
                self.assertTrue(post_scene(policy, "trace-post-" + case))
                self.assertEqual(reconcile.call_count, 3 if case == "flow" else 0)

    def test_early_commit_and_no_write_are_rejected(self):
        def premature(db, *args):
            db.commit()
            return "applied"

        with self.assertRaisesRegex(ValueError, "外层"):
            post_scene(Policies(post_usage=premature), "trace-post-replay")
        with self.assertRaisesRegex(ValueError, "行数"):
            post_scene(Policies(post_usage=Mock(return_value="applied")), "trace-post-replay")
