import sqlite3
import unittest
from unittest.mock import Mock

from .page_inbox import DISK, PICK_TWO
from .read_outbox import pending, play
from .runtime import Policies


class ReadOutboxTests(unittest.TestCase):
    def test_restart_and_replay_observe_committed_fixture(self):
        def fixture(db, reply, version, mark, append):
            self.assertTrue(db.in_transaction)
            self.assertEqual((reply, version, mark), (PICK_TWO, 1, DISK.bookmark))
            self.assertEqual(pending(db), ())
            db.execute("INSERT INTO menu_log VALUES ('m4',2,'b',?,'selected')", (PICK_TWO.text,))
            db.execute("INSERT INTO read_outbox VALUES ('m4','b','d7',4,2,2)")
            return "appended"

        def repeat(db, *args):
            self.assertEqual(pending(db), (("m4", "b", "d7", 4, 2, 2),))
            return "replay"

        steps = iter([fixture, repeat])
        policy = Policies(enqueue_read=lambda *args: next(steps)(*args), append_menu=Mock())
        self.assertIn("replay", play(policy, "outbox-replay")[-1])

    def test_trigger_aborts_after_log_write(self):
        def failed(db, *args):
            db.execute("INSERT INTO menu_log VALUES ('m4',2,'b',?,'selected')", (PICK_TWO.text,))
            db.execute("INSERT INTO read_outbox VALUES ('m4','b','d7',4,2,2)")
            self.fail("未触发写入故障")

        policy = Policies(enqueue_read=failed, append_menu=Mock())
        self.assertIn("已回滚", play(policy, "outbox-abort")[0])
        unrelated = Mock(side_effect=sqlite3.IntegrityError("other"))
        with self.assertRaisesRegex(sqlite3.IntegrityError, "other"):
            play(Policies(enqueue_read=unrelated, append_menu=Mock()), "outbox-abort")

    def test_rejects_orphan_and_missing_job(self):
        def orphan(db, *args):
            db.execute("INSERT INTO read_outbox VALUES ('m4','b','d7',4,2,2)")
            return "stale"

        def missing(db, *args):
            db.execute("INSERT INTO menu_log VALUES ('m4',2,'b',?,'selected')", (PICK_TWO.text,))
            return "appended"

        with self.assertRaisesRegex(ValueError, "旧版本"):
            play(Policies(enqueue_read=orphan, append_menu=Mock()), "outbox-stale")
        with self.assertRaisesRegex(ValueError, "书签快照"):
            play(Policies(enqueue_read=missing, append_menu=Mock()), "outbox-restart")
