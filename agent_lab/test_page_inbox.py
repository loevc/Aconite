import sqlite3
import unittest
from contextlib import closing
from threading import get_ident
from unittest.mock import Mock

from .localized_report import LOST_KEY
from .page_inbox import attempt, inbox, play, publish_once, race, rows, visible_pages
from .runtime import Policies


class PageInboxTests(unittest.TestCase):
    def test_uncommitted_pointer_is_invisible_to_other_connection(self):
        with inbox() as path, closing(sqlite3.connect(path)) as reader:
            with reader:
                reader.execute("INSERT INTO pages VALUES ('d7', 3, 1, '旧版')")
                reader.execute("INSERT INTO published VALUES ('d7', 3, 1)")

            def switch(db, *args):
                db.execute("UPDATE published SET revision=4 WHERE delivery='d7'")
                self.assertEqual(visible_pages(reader, "d7"), ((3, 1, "旧版"),))
                return "published"

            publish_once(path, switch, 4, 1)
            self.assertEqual(visible_pages(reader, "d7")[0][0], 4)

    def test_reader_sees_only_committed_complete_version(self):
        def receive(db, key, body):
            db.execute("INSERT INTO pages VALUES ('d7', 4, 3, ?)", (body,))
            return "accepted"

        def publish(db, delivery, revision, total):
            if len(rows(db)) == 3:
                return "pending"
            db.execute("UPDATE published SET revision=4, total=3 WHERE delivery='d7'")
            return "published"

        lines = play(Policies(receive_page=receive, publish_report=publish), "inbox-publish-flow")
        self.assertIn("v3/1", lines[0])
        self.assertNotIn("v4/", lines[0])
        self.assertEqual(lines[1].count("v4/"), 3)
        self.assertNotIn("v3/", lines[1])

    def test_wrong_page_numbers_rejected_even_with_matching_count(self):
        policy = Policies(publish_report=Mock(return_value="published"))
        with self.assertRaisesRegex(ValueError, "不完整"):
            play(policy, "inbox-publish-hole")

    def test_nonpublication_cannot_change_pointer(self):
        def invalid(db, *args):
            db.execute("INSERT INTO published VALUES ('d7', 4, 1)")
            return "pending"

        with inbox() as path, closing(sqlite3.connect(path)) as reader:
            with self.assertRaisesRegex(ValueError, "指针"):
                publish_once(path, invalid, 4, 2)
            self.assertEqual(visible_pages(reader, "d7"), ())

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
