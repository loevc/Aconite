import sqlite3
import unittest
from contextlib import closing
from threading import get_ident
from unittest.mock import Mock

from .page_inbox import inbox
from .read_outbox import GRANT
from .read_receiver import SENT, create_receiver, play, receive_once, records, store_grant, target
from .runtime import Policies


class ReceiverTransactionTests(unittest.TestCase):
    def test_concurrent_connections_see_one_committed_receipt(self):
        workers = set()

        def fixture(db, ticket, body, now):
            self.assertTrue(db.in_transaction)
            workers.add(get_ident())
            if len(workers) == 1:
                db.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)", (*target(SENT), body))
                return "accepted"
            self.assertEqual(records(db, "received"), ((*target(SENT), body),))
            return "duplicate"

        lines = play(Policies(accept_read=fixture), "receive-race")
        self.assertEqual(len(workers), 2)
        self.assertIn("共收录 1 条", lines[0])

    def test_invalid_receipt_rolls_back_and_preserves_grants(self):
        def mutate(db, *args):
            db.execute("DELETE FROM grants")
            return "denied"

        def stray(db, *args):
            db.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)", (*target(SENT), "错误"))
            return "denied"

        with inbox() as path, closing(sqlite3.connect(path)) as admin:
            with admin:
                create_receiver(admin)
                store_grant(admin, SENT)
            for hook in (mutate, stray, Mock(return_value="accepted"), Mock(return_value="ok")):
                with self.assertRaises(ValueError):
                    receive_once(path, hook, SENT, "原文", 12)
                self.assertEqual(records(admin, "received"), ())
                self.assertEqual(len(records(admin, "grants")), 1)

    def test_receiver_observes_committed_regrant_after_send(self):
        def inspect(db, ticket, body, now):
            self.assertEqual((ticket.epoch, now), (3, 13))
            self.assertEqual(records(db, "grants")[0][-2], 4)
            return "denied"

        policy = Policies(guard_read=Mock(side_effect=[GRANT, SENT]), accept_read=inspect)
        self.assertIn("收录 0 条", play(policy, "receive-flow")[-1])

    def test_revoked_repeat_keeps_prior_record(self):
        outcomes = iter(["accepted", "duplicate", "conflict", "denied"])

        def script(db, ticket, body, now):
            outcome = next(outcomes)
            if outcome == "accepted":
                db.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)", (*target(SENT), body))
            if outcome == "denied":
                self.assertEqual(records(db, "grants"), ())
            return outcome

        self.assertIn("已保存 1 条", play(Policies(accept_read=script), "receive-repeat")[-1])
        self.assertIn("已保存 0 条", play(Policies(accept_read=Mock(return_value="denied")), "receive-revoke")[-1])
