import unittest
from unittest.mock import Mock

from .runtime import Policies
from .token_stream import UsageUpdate
from .usage_ledger import ESTIMATE, FINAL, OWNER, post_scene


class UsageLedgerTests(unittest.TestCase):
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
