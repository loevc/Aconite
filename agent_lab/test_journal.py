"""只测试存储基础设施和场景编排，SQL 补全由各题 check 验收。"""

from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from .journal import Entry, WriteFault, connect, play, read, save, version
from .runtime import Checkpoint, Event, Policies


class JournalTest(unittest.TestCase):
    def test_writeback_reopens_before_verifying(self):
        first = Event("status", "stopped")
        second = Event("logs", "no space")
        third = Event("disk", "100%")
        added = Entry("DB-7", 3, third)
        before = Checkpoint((first, second), ("status", "logs"), 2, 4)
        after = Checkpoint((first, second, third), ("status", "logs", "disk"), 3, 4)

        def fixed_commit(db, append, advance):
            db.execute("INSERT INTO journal VALUES ('DB-7', 3, 'disk', '100%')")
            db.execute("UPDATE heads SET version = 3")
            return "saved"

        policy = Policies(remaining=Mock(return_value=2), restore=Mock(side_effect=[before, after]),
                          delta=Mock(side_effect=[(added,), ()]), atomic=Mock(side_effect=fixed_commit),
                          append=Mock(), advance=Mock())
        result = play(policy, "writeback")
        self.assertEqual(policy.restore.call_args.args[1], 3)
        self.assertEqual(policy.delta.call_args.args[1][-1], added)
        policy.atomic.assert_called_once()
        self.assertEqual(result[-1], "写回 1 条，重连版本 3，再次写回 0 条")

    def test_writeback_stops_on_conflict(self):
        before = Checkpoint((Event("status", "stopped"), Event("logs", "no space")),
                            ("status", "logs"), 2, 4)
        added = Entry("DB-7", 3, Event("disk", "100%"))
        policy = Policies(remaining=Mock(return_value=2), restore=Mock(return_value=before),
                          delta=Mock(return_value=(added,)), atomic=Mock(return_value="conflict"),
                          append=Mock(), advance=Mock())
        with self.assertRaisesRegex(ValueError, "写回冲突"):
            play(policy, "writeback")
        policy.restore.assert_called_once()

    def test_restart_reads_committed_child_data_and_resumes(self):
        first = Event("status", "stopped")
        second = Event("logs", "no space")
        snapshot = Checkpoint((first, second), ("status", "logs"), 2, 4)
        policy = Policies(restore=Mock(return_value=snapshot), remaining=Mock(return_value=2))
        lines = play(policy, "restart-db")
        policy.restore.assert_called_once_with("DB-7", 2,
                                               (Entry("DB-7", 1, first), Entry("DB-7", 2, second)), 4)
        policy.remaining.assert_called_once_with(snapshot, 4)
        self.assertEqual(lines, ("恢复版本 2，新增调用 ['disk']", "脚本结束，累计步数 4"))

    def test_invalid_snapshot_stops_before_runtime(self):
        policy = Policies(restore=Mock(side_effect=ValueError), remaining=Mock())
        lines = play(policy, "damaged-db")
        self.assertEqual(lines, ("检查点校验失败，未恢复",))
        self.assertEqual(policy.restore.call_args.args[2], (Entry("DB-7", 2, Event("logs", "no space")),))
        policy.remaining.assert_not_called()

    def test_step_binds_both_operations_to_same_connection_and_version(self):
        policy = Policies(atomic=Mock(), append=Mock(), advance=Mock())
        item = Entry("DB-7", 2, Event("logs", "no space"))
        with connect() as db:
            save(policy, db, item)
            handed_db, append, advance = policy.atomic.call_args.args
            self.assertIs(handed_db, db)
            policy.append.assert_not_called()
            append()
            advance()
            policy.append.assert_called_once_with(db, item)
            policy.advance.assert_called_once_with(db, "DB-7", 1)

    def test_fault_occurs_before_advancing_version(self):
        policy = Policies(atomic=Mock(), append=Mock(), advance=Mock())
        with connect() as db:
            save(policy, db, Entry("A", 1, Event("status", "off")), fault=True)
            with self.assertRaises(WriteFault):
                policy.atomic.call_args.args[2]()
            policy.advance.assert_not_called()

    def test_second_writer_can_refresh_after_first_commit(self):
        def first_commit(db, task, expected):
            self.assertTrue(db.in_transaction)
            if version(db, task) == 0:
                db.execute("UPDATE heads SET version = 1")
            return True

        for case, expected in (("stale", 0), ("refresh", 1)):
            advance = Mock(side_effect=first_commit)
            play(Policies(advance=advance), case)
            a, b = advance.call_args_list
            self.assertIsNot(a.args[0], b.args[0])
            self.assertEqual(a.args[2], 0)
            self.assertEqual(b.args[2], expected)

    def test_reopen_orders_and_scopes_records(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.db"
            with connect(path) as db:
                db.executemany("INSERT INTO journal VALUES (?, ?, ?, ?)", [
                    ("A", 2, "logs", "中文"), ("B", 1, "disk", "full"), ("A", 1, "status", "off")])
                with self.assertRaises(sqlite3.IntegrityError):
                    db.execute("INSERT INTO journal VALUES ('A', 1, 'status', 'on')")
            with connect(path) as db:
                self.assertEqual(read(db, "A"), (Entry("A", 1, Event("status", "off")),
                                                 Entry("A", 2, Event("logs", "中文"))))

    def test_delivery_uses_separate_write_transactions(self):
        def capture(db, item):
            self.assertTrue(db.in_transaction)
            return "observed"

        for case in ("journal", "collision"):
            append = Mock(side_effect=capture)
            play(Policies(append=append), case)
            first, second = append.call_args_list
            self.assertIsNot(first.args[0], second.args[0])
            self.assertEqual(first.args[1] == second.args[1], case == "journal")
            self.assertEqual(first.args[1].task, second.args[1].task)
            self.assertEqual(first.args[1].seq, second.args[1].seq)
