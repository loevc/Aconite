import sqlite3
import unittest
from contextlib import closing
from dataclasses import astuple
from threading import get_ident
from unittest.mock import Mock

from .evidence_journal import PROBE_INTENT, create_intents, create_journal, create_wakeups, wakeups
from .page_inbox import inbox
from .runtime import Policies
from .wake_workers import WakeLease, create_leases, leases, play, take_once


class WakeWorkerTests(unittest.TestCase):
    def test_two_connections_observe_one_committed_lease(self):
        workers = set()

        def race(db, worker, now, ttl):
            self.assertTrue(db.in_transaction)
            workers.add(get_ident())
            if len(workers) == 1:
                db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1',?,1,37)", (worker,))
                return WakeLease(PROBE_INTENT, worker, 1, 37)
            self.assertEqual(len(leases(db)), 1)
            self.assertNotEqual(leases(db)[0][2], worker)
            return None

        lines = play(Policies(lease_wakeup=race), "trace-lease-race")
        self.assertEqual(len(workers), 2)
        self.assertIn("另一位未领取", lines[0])

    def test_defer_does_not_reset_generation(self):
        def postpone(db, ticket, result):
            db.execute("UPDATE wakeups SET resume_at=40")
            return "saved"

        seen = []

        def steps(db, worker, now, ttl):
            seen.append(now)
            if now == 32:
                db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1','甲',1,37)")
                return WakeLease(PROBE_INTENT, worker, 1, 37)
            self.assertEqual(leases(db), (("run-7", "p-1", "甲", 1, 37),))
            if now >= 37:
                self.assertEqual(wakeups(db)[0][2], 40)
            if now == 40:
                db.execute("UPDATE wake_leases SET worker='乙', generation=2, expires=45")
                return WakeLease(PROBE_INTENT, worker, 2, 45)
            return None

        lines = play(Policies(lease_wakeup=steps, defer_evidence=postpone), "trace-lease-flow")
        self.assertEqual(seen, [32, 36, 37, 40])
        self.assertIn("第 40 刻", lines[-1])

    def test_rejects_inconsistent_lease_and_cleans_up_on_settlement(self):
        def overwrite(db, *args):
            db.execute("DELETE FROM wakeups")

        with inbox() as path, closing(sqlite3.connect(path)) as db:
            with db:
                create_journal(db)
                create_intents(db)
                create_wakeups(db)
                create_leases(db)
                db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(PROBE_INTENT))
                db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
            for take in (overwrite, Mock(return_value=WakeLease(PROBE_INTENT, "甲", 1, 37))):
                with self.assertRaises(ValueError):
                    take_once(path, take, "甲", 32, 5)
                self.assertEqual(wakeups(db), (("run-7", "p-1", 32),))
                self.assertEqual(leases(db), ())
            with db:
                db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1','甲',1,37)")
                db.execute("DELETE FROM intents")
            self.assertEqual((leases(db), wakeups(db)), ((), ()))
