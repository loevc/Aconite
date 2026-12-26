"""使用固定的数据库样本验证发件箱场景。"""

import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from .outbox import play, race, report, store
from .runtime import Policies


class OutboxTest(unittest.TestCase):
    def test_retry_is_scheduled_against_persisted_lease(self):
        def seed(db, _):
            db.execute("INSERT INTO reports VALUES ('DB-7',1,'sample','[1]')")
            db.execute("INSERT INTO outbox VALUES ('DB-7',1,'A',20,1,0)")

        for case, scheduled, deadline in (("retry-window", 20, 21), ("retry-cutoff", None, 20)):
            policy = Policies(enqueue=seed, claim=Mock(side_effect=[1, 2, 3]),
                              delivery=Mock(return_value="duplicate"), ack=Mock(return_value=True),
                              receipt=Mock(side_effect=[False, True]), backoff=Mock(return_value=scheduled))
            lines = play(policy, case)
            policy.backoff.assert_called_once_with("stale", 2, 16, 20, deadline)
            if scheduled is None:
                self.assertIn("停止重投", lines)
                self.assertEqual(policy.claim.call_count, 2)
                policy.ack.assert_not_called()
            else:
                self.assertEqual(policy.claim.call_args.args[3:], ("C", 20, 5))
                self.assertEqual(policy.ack.call_args.args[3:], ("C", 3, 20))
                self.assertEqual(policy.delivery.call_args.args[1].attempt, 3)

    def test_child_delivery_survives_missing_ack(self):
        def seed(db, _):
            db.execute("""INSERT INTO reports VALUES ('DB-7',1,'诊断摘要','[3, 1]')""")
            db.execute("INSERT INTO outbox VALUES ('DB-7',1,'A',15,1,0)")

        def mark(db, *_):
            db.execute("UPDATE outbox SET sent=1")
            return True

        for case, decision, valid in (("lost-ack", "duplicate", True),
                                      ("old-reply", "duplicate", False),
                                      ("body-conflict", "conflict", False)):
            with self.subTest(case=case):
                policy = Policies(enqueue=seed, claim=Mock(side_effect=[1, 2]),
                                  delivery=Mock(return_value=decision), ack=Mock(side_effect=mark),
                                  receipt=Mock(return_value=valid))
                lines = play(policy, case)
                records, outgoing = policy.delivery.call_args.args
                self.assertEqual(len(records), 1)
                self.assertEqual(records[0].body, "诊断摘要")
                self.assertEqual(records[0].refs, (3, 1))
                self.assertEqual((records[0].attempt, outgoing.attempt), (1, 2))
                self.assertEqual(records[0].body == outgoing.body, case != "body-conflict")
                _, reply = policy.receipt.call_args.args
                self.assertEqual(reply.attempt, 1 if case == "old-reply" else 2)
                self.assertEqual(policy.ack.call_count, int(valid))
                self.assertTrue(lines[-1].endswith(f"发送标记 {int(valid)}"))

    def test_late_confirmation_carries_original_generation(self):
        for worker in ("A", "B"):
            with TemporaryDirectory() as root:
                path = Path(root) / "reports.db"
                with store(path) as db:
                    db.execute("INSERT INTO reports VALUES ('DB-7', 1, 'sample', '[]')")
                    db.execute("INSERT INTO outbox VALUES ('DB-7', 1, NULL, 0, 2, 1)")
                policy = Policies(claim=Mock(side_effect=[1, 2]), ack=Mock(side_effect=[False, True]))
                lines = race(policy, path, worker)
                old, new = policy.ack.call_args_list
                self.assertEqual(old.args[1:], ("DB-7", 1, "A", 1, 16))
                self.assertEqual(new.args[1:], ("DB-7", 1, worker, 2, 17))
                self.assertEqual(lines[0], "旧确认 False，新确认 True")

    def test_workers_use_distinct_connections_and_virtual_times(self):
        for case, time in (("leased", 14), ("takeover", 15)):
            policy = Policies(enqueue=Mock(), claim=Mock(side_effect=[1, None]))
            play(policy, case)
            first, second = policy.claim.call_args_list
            self.assertIsNot(first.args[0], second.args[0])
            self.assertEqual(first.args[1:], ("DB-7", 1, "A", 10, 5))
            self.assertEqual(second.args[1:], ("DB-7", 1, "B", time, 5))

    def test_boolean_is_not_a_generation(self):
        with self.assertRaisesRegex(ValueError, "租约代次"):
            play(Policies(enqueue=Mock(), claim=Mock(return_value=True)), "takeover")

    def test_enqueue_runs_inside_transaction(self):
        def probe(db, item):
            self.assertTrue(db.in_transaction)
            self.assertEqual(item, report())
            db.execute("INSERT INTO reports VALUES ('test', 1, 'sample', '[]')")

        policy = Policies(enqueue=probe)
        self.assertEqual(play(policy, "abort-report")[-1], "已保存报告 0，待投递 0")
        self.assertEqual(play(policy, "outbox")[-1], "已保存报告 1，待投递 0")

    def test_orphan_message_rejected(self):
        with store() as db, self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO outbox(ticket, version) VALUES ('missing', 1)")

    def test_early_commit_is_detected(self):
        with self.assertRaisesRegex(ValueError, "提前"):
            play(Policies(enqueue=Mock(side_effect=lambda db, _: db.commit())), "outbox")
