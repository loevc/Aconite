import sqlite3
import unittest
from contextlib import closing
from threading import get_ident
from unittest.mock import Mock

from .localized_report import LOST_KEY
from .page_inbox import attempt, inbox, play, race, rows
from .runtime import Policies


class PageInboxTests(unittest.TestCase):
    def test_two_workers_see_committed_prefix(self):
        workers = []

        def scripted(db, key, body):
            self.assertTrue(db.in_transaction)
            workers.append(get_ident())
            if len(workers) == 1:
                db.execute("INSERT INTO pages VALUES ('d7', 4, 2, ?)", (body,))
                return "accepted"
            self.assertEqual(len(rows(db)), 2)
            return "duplicate"

        lines = play(Policies(receive_page=scripted), "inbox-race")
        self.assertEqual(len(set(workers)), 2)
        self.assertEqual(lines[-1], "已提交页码 1,2")

    def test_conflict_preserves_winner_in_either_order(self):
        def script(db, key, body):
            if len(rows(db)) == 2:
                return "conflict"
            db.execute("INSERT INTO pages VALUES ('d7', 4, 2, ?)", (body,))
            return "accepted"

        with inbox() as path:
            bodies = ("甲", "乙")
            results = race(path, script, bodies)
            self.assertCountEqual(results, ("accepted", "conflict"))
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(rows(db)[-1][-1], bodies[results.index("accepted")])

    def test_inconsistent_write_is_rolled_back(self):
        def invalid(db, key, body):
            db.execute("UPDATE pages SET body='覆盖'")
            return "duplicate"

        with inbox() as path, closing(sqlite3.connect(path)) as db:
            first = rows(db)
            for hook in (invalid, Mock(return_value="accepted")):
                with self.assertRaises(ValueError):
                    attempt(path, hook, LOST_KEY, "乙")
                self.assertEqual(rows(db), first)
