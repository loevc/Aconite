import sqlite3
import unittest
from contextlib import closing
from dataclasses import replace
from unittest.mock import Mock

from .answer_signals import READER, prepare, revision, run_writer, signal_scene
from .page_inbox import inbox
from .runtime import Policies


class AnswerSignalTests(unittest.TestCase):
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
