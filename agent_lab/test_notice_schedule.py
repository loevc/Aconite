import sqlite3
import unittest
from contextlib import closing
from unittest.mock import Mock

from .notice_effects import KEY
from .notice_schedule import (NoticeSlot, NoticeTick, backoff_scene, checkpoint_fixture,
                              read_checkpoint, restore_scene, save_scene, schedule_rows,
                              write_checkpoint)
from .page_inbox import inbox
from .runtime import Policies


class NoticeScheduleTests(unittest.TestCase):
    def test_save_rollback_and_round_trip(self):
        b, c, e = ((KEY[0], token) for token in "BCE")
        pending = (NoticeSlot(b, 20, 2),)
        initial = tuple(NoticeSlot((KEY[0], t), 12) for t in "FEAGH") + pending

        def scripted_save(db, parked, tick):
            self.assertEqual((parked, tick), ((c,), NoticeTick(pending, (e,))))
            db.execute("DELETE FROM schedule")
            db.executemany("INSERT INTO schedule VALUES (?,?,?,?,?)",
                           [(1, *b, 20, 2), (2, *c, None, 4), (3, *e, None, 4)])

        def scripted_tick(items, now, limit, execute):
            self.assertEqual((items, now, limit), (initial, 12, 32))
            self.assertEqual([execute(slot.key) for slot in items[:5]],
                             ["applied", "retry", "applied", "applied", "applied"])
            return NoticeTick(pending, (e,))

        restore = Mock(side_effect=[NoticeTick(initial, (c,)), NoticeTick(pending, (c, e))])
        policy = Policies(save_notices=scripted_save, tick_notices=scripted_tick, restore_notices=restore)
        for case in ("rollback", "merge", "flow"):
            self.assertTrue(save_scene(policy, "trace-save-" + case))
        self.assertEqual(restore.call_count, 2)

    def test_save_rejects_premature_commit_and_missing_rows(self):
        with inbox() as path:
            checkpoint_fixture(path)
            with self.assertRaisesRegex(ValueError, "调用方"):
                write_checkpoint(path, lambda db, old, tick: db.commit(), (), NoticeTick((), ()))
            self.assertEqual(len(schedule_rows(path)), 7)
        with self.assertRaisesRegex(ValueError, "旧隔离"):
            save_scene(Policies(save_notices=Mock(return_value=None)), "trace-save-merge")

    def test_checkpoint_is_read_only_and_bounded(self):
        def multiple(db, now):
            db.execute("SELECT 1")
            db.execute("SELECT 2")

        with inbox() as path:
            checkpoint_fixture(path)
            with self.assertRaisesRegex(AssertionError, "一次查询"):
                read_checkpoint(path, multiple, 12)
            with self.assertRaises(sqlite3.OperationalError):
                read_checkpoint(path, lambda db, now: db.execute("UPDATE schedule SET due=0"), 12)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT token FROM notices WHERE done=1").fetchall(), [("D",)])

    def test_corrupt_checkpoint_is_not_a_new_task(self):
        def reject(db, now):
            self.assertEqual(db.execute("SELECT due, failures FROM schedule WHERE token='C'").fetchone(), (None, 2))
            raise ValueError("隔离状态异常")

        self.assertTrue(restore_scene(Policies(restore_notices=reject), "trace-restore-corrupt"))
        with self.assertRaisesRegex(ValueError, "损坏"):
            restore_scene(Policies(restore_notices=Mock(return_value=NoticeTick((), ()))), "trace-restore-corrupt")

    def test_restored_attempt_counts_reach_parking_threshold(self):
        a, b, c, e, f, g, h = ((KEY[0], token) for token in "ABCEFGH")
        pending = (NoticeSlot(f, 10, 1), NoticeSlot(e, 12, 3), NoticeSlot(a, 12, 1),
                   NoticeSlot(g, 12), NoticeSlot(h, 12), NoticeSlot(b, 20, 2))

        def replay(items, now, limit, execute):
            self.assertEqual((items, now, limit), (pending, 12, 32))
            self.assertEqual([execute(k) for k in (f, e, a, g, h)],
                             ["applied", "retry", "applied", "applied", "applied"])
            return NoticeTick((pending[-1],), (e,))

        policy = Policies(restore_notices=Mock(return_value=NoticeTick(pending, (c,))), tick_notices=replay)
        self.assertEqual(len(restore_scene(policy, "trace-restore-flow")), 2)

    def test_four_failures_and_early_parking(self):
        def replay(pending, now, limit, run):
            self.assertEqual((now, limit), (pending[0].due, 1))
            self.assertEqual(run(KEY), "retry")
            return next(script)

        script = iter((NoticeTick((NoticeSlot(KEY, 12, 1),), ()),
                       NoticeTick((NoticeSlot(KEY, 16, 2),), ()),
                       NoticeTick((NoticeSlot(KEY, 24, 3),), ()), NoticeTick((), (KEY,))))
        lines = backoff_scene(Policies(tick_notices=replay), "trace-backoff-park")
        self.assertIn("24", lines[0])
        with self.assertRaisesRegex(ValueError, "隔离"):
            backoff_scene(Policies(tick_notices=Mock(return_value=NoticeTick((), (KEY,)))),
                          "trace-backoff-park")

    def test_lost_reply_does_not_block_others(self):
        a, b, c = KEY, (KEY[0], "B"), (KEY[0], "C")
        later = NoticeSlot(a, 12, 1)

        def replay(pending, now, limit, run):
            key, expected, rest = next(script)
            self.assertEqual(limit, 1)
            self.assertIn(key, [item.key for item in pending])
            self.assertEqual(run(key), expected)
            return NoticeTick(rest, ())

        def execute(db, key, downstream):
            if not seen:
                with self.assertRaises(TimeoutError):
                    downstream(key, "changed")
                seen.append(key)
                return "retry"
            self.assertTrue(downstream(key, "changed"))
            db.execute("UPDATE notices SET done=1 WHERE token=?", (key[1],))
            return "applied"

        seen = []
        policy = Policies(tick_notices=replay, execute_notice=execute)
        for case in ("fair", "flow"):
            script = iter(((a, "retry", (NoticeSlot(b, 10), NoticeSlot(c, 11), later)),
                           (b, "applied", (NoticeSlot(c, 11), later)),
                           (c, "done" if case == "fair" else "applied", (later,)),
                           (a, "applied", ())))
            self.assertTrue(backoff_scene(policy, "trace-backoff-" + case))
            self.assertIsNone(next(script, None))
        self.assertEqual(seen, [a])
