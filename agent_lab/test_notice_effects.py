import sqlite3
import unittest
from contextlib import closing
from unittest.mock import Mock

from .notice_effects import KEY, crash_after_wake, effect_scene, wake
from .notice_inbox import ROW
from .page_inbox import inbox
from .runtime import Policies


class NoticeEffectTests(unittest.TestCase):
    def test_child_commit_survives_exit(self):
        with inbox() as path:
            remote = path.with_name("effects.sqlite")
            crash_after_wake(remote)
            self.assertEqual(wake(remote, KEY, "changed"), 0)
            with self.assertRaisesRegex(ValueError, "改变状态"):
                wake(remote, KEY, "reset")
            self.assertEqual(wake(remote, ("other", "A"), "changed"), 1)
            with closing(sqlite3.connect(remote)) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM effects").fetchone(), (2,))

    def test_scheduled_interleaving_and_replay(self):
        def accept(db, notice):
            if next(first):
                db.execute("INSERT INTO notices VALUES (?,?,?,?,?,?,?,?,?,?)", ROW)
                return "new"
            return "duplicate"

        def replay(db, key, invoke):
            step = next(steps)
            if step == "skip":
                return "done"
            self.assertTrue(invoke(key, "changed"))
            if step == "late":
                return "done"
            db.execute("UPDATE notices SET done=1")
            return "applied"

        first = iter((True, False))
        policy = Policies(accept_notice=accept, execute_notice=replay)
        for case in ("crash", "race", "flow"):
            with self.subTest(case=case):
                steps = iter(("late", "ack", "skip") if case == "race" else ("ack", "skip"))
                self.assertIn("一条唤醒记录", effect_scene(policy, "trace-effect-" + case)[1])
                self.assertIsNone(next(steps, None))

    def test_cannot_hold_transaction_during_wake(self):
        def locked(db, key, invoke):
            db.execute("BEGIN IMMEDIATE")
            invoke(key, "changed")

        with self.assertRaisesRegex(ValueError, "释放事务"):
            effect_scene(Policies(execute_notice=locked), "trace-effect-race")
        with self.assertRaisesRegex(ValueError, "返回值"):
            effect_scene(Policies(execute_notice=Mock(return_value="retry")), "trace-effect-race")
