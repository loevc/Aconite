import sqlite3
import unittest
from contextlib import closing
from dataclasses import replace
from unittest.mock import Mock

from .answer_signals import READER, checked_poll, fanout_scene, prepare, revision, rotate_scene, run_writer, signal_scene
from .page_inbox import inbox
from .runtime import Policies


class AnswerSignalTests(unittest.TestCase):
    def test_rotate_quiet_rounds(self):
        script = iter([(0, 32, ()), (32, 64, ()), (64, 26, ((5, "changed"),))])

        def replay(items, start, budget, poll):
            cursor, end, local = next(script)
            self.assertEqual((start, budget), (cursor, 1))
            group = items[64:] + items[:26] if start == 64 else items[start:end]
            self.assertEqual(poll(group), local)
            return end, ((69, "changed"),) if local else ()

        self.assertEqual(len(rotate_scene(Policies(rotate_subscriptions=replay), "trace-rotate-fair")), 3)
        with self.assertRaisesRegex(ValueError, "起点"):
            rotate_scene(Policies(rotate_subscriptions=Mock(return_value=(0, ()))), "trace-rotate-fair")

    def test_rotate_wrap_and_sql_fixture(self):
        def query(db, group):
            rows = db.execute("SELECT ticket FROM answer_changes WHERE revision=1")
            self.assertEqual({row[0] for row in rows}, {"job-69", "job-0", "job-31", "job-64"})
            return next(script)

        def replay(items, start, budget, poll):
            self.assertEqual((start, budget), (65, 2))
            self.assertEqual(poll(items[65:] + items[:27]), ((4, "changed"), (5, "changed")))
            self.assertEqual(poll(items[27:59]), ((4, "changed"),))
            return 59, ((69, "changed"), (0, "changed"), (31, "changed"))

        script = iter([((4, "changed"), (5, "changed")), ((4, "changed"),)])
        policy = Policies(rotate_subscriptions=replay, poll_subscriptions=query)
        self.assertEqual(rotate_scene(policy, "trace-rotate-wrap"), rotate_scene(policy, "trace-rotate-flow"))
        self.assertIsNone(next(script, None))

    def test_batch_guard_counts_queries(self):
        def repeated(db, batch):
            for _ in batch:
                db.execute("SELECT 1")

        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("BEGIN")
            with self.assertRaisesRegex(ValueError, "一条查询"):
                checked_poll(db, repeated, (1, 2))
            self.assertEqual(checked_poll(db, lambda conn, items: (), ()), ())

    def test_fanout_checks_per_window_progress_and_rechecks_access(self):
        def scripted(db, batch):
            self.assertEqual(batch[1], batch[4])
            self.assertEqual(batch[3].seen, 1)
            rows = db.execute("SELECT viewer,ticket,revision FROM answer_changes WHERE revision>0").fetchall()
            self.assertEqual(rows, [("甲", "T7", 1)])
            return ((1, "changed"), (4, "changed"))

        checks = []

        def recheck(db, who, epoch, version, load):
            checks.append(who)
            self.assertEqual(db.execute("SELECT enabled FROM answer_grants WHERE viewer='甲' AND ticket='T7'").fetchone(), (0,))

        policy = Policies(poll_subscriptions=scripted, audience_answer=recheck)
        self.assertIn("均未打开", fanout_scene(policy, "trace-fanout-flow")[0])
        self.assertEqual(checks, [READER, READER])

    def test_fanout_regrant_and_missing_revision(self):
        def regrant(db, batch):
            self.assertEqual([s.epoch for s in batch[:2]], [3, 4])
            self.assertEqual(db.execute("SELECT MAX(revision) FROM answer_changes").fetchone(), (2,))
            return ((0, "stale"), (1, "changed"))

        def missing(db, batch):
            self.assertEqual(db.execute("SELECT COUNT(*) FROM answer_changes WHERE ticket='T8'").fetchone(), (0,))
            self.assertEqual(batch[2].seen, 6)
            return ((0, "reset"), (2, "reset"))

        for case, script in (("regrant", regrant), ("reset", missing)):
            lines = fanout_scene(Policies(poll_subscriptions=script), "trace-fanout-" + case)
            self.assertIn("一次查询", lines[0])

    def test_child_exit_keeps_revision_atomic_and_reader_specific(self):
        with inbox() as path:
            prepare(path)
            run_writer(path, "rollback")
            self.assertEqual(revision(path, READER), 0)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM answer_index").fetchone(), (0,))
                self.assertEqual(db.execute("SELECT COUNT(*) FROM answer_payloads").fetchone(), (0,))
            run_writer(path, "other")
            self.assertEqual(revision(path, READER), 0)
            self.assertEqual(revision(path, replace(READER, viewer="乙")), 1)

    def test_timeout_alone_must_not_end_the_check(self):
        def incomplete(seen, local, durable, pause):
            local()
            durable()
            return pause(0)

        with self.assertRaisesRegex(ValueError, "重新读取"):
            signal_scene(Policies(durable_wait=incomplete), "trace-signal-rollback")

    def test_committed_changes_cause_reauthorization(self):
        def scripted_wait(seen, local, durable, pause):
            self.assertEqual(local(), 0)
            self.assertEqual(durable(), 0)
            self.assertFalse(pause(0))
            self.assertEqual(durable(), 1)
            return True

        def two_probes(budget, revision, probe, wait):
            self.assertEqual(revision(), 0)
            self.assertEqual(probe(), ("pending", None))
            self.assertTrue(wait(0))
            self.assertEqual(revision(), 1)
            return probe()

        def lookup(db, reader, epoch, version, load):
            self.assertEqual(reader, READER)
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            if db.execute("SELECT entry FROM answer_index").fetchone():
                return load(91)

        read = Mock(side_effect=lookup)
        policy = Policies(durable_wait=scripted_wait, await_answer=two_probes, audience_answer=read)
        self.assertIn("answered", signal_scene(policy, "trace-signal-flow")[-1])
        self.assertEqual(read.call_count, 2)
        self.assertIn("unavailable", signal_scene(policy, "trace-signal-revoke")[-1])
        self.assertEqual(read.call_count, 2)
