import sqlite3
import unittest
from contextlib import closing
from unittest.mock import Mock

from .page_inbox import DISK, NETWORK, PICK_TWO, Reading, inbox
from .read_outbox import Receiver, create_outbox, finish_read, pending, play
from .runtime import Policies


class ReadOutboxTests(unittest.TestCase):
    def test_guard_checks_each_boundary_and_retains_denied_jobs(self):
        from .read_outbox import GRANT, GUARD_CASES

        def attempt(key, mark, read, send, finish):
            page = read(mark)
            self.assertEqual(send(key, mark, page.body), "accepted")
            self.assertTrue(finish(key, mark))
            return "done"

        for case, (first, second, allowed) in GUARD_CASES.items():
            with self.subTest(case=case):
                decisions = ([None], [first, None], [first, second])[allowed]
                guard = Mock(side_effect=decisions)
                reader = Mock(return_value=Reading(4, 2, "磁盘结论", None))
                policy = Policies(guard_read=guard, read_report=reader, deliver_read=attempt)
                lines = play(policy, case)
                self.assertEqual(guard.call_count, len(decisions))
                self.assertEqual(reader.call_count, int(allowed > 0))
                task = GRANT.recipient, GRANT.key, GRANT.mark
                self.assertEqual(guard.call_args_list[0].args, ("read", *task, 10, first, None))
                if allowed:
                    self.assertEqual(guard.call_args_list[1].args, ("send", *task, 11, second, first))
                self.assertIn("剩余待办 0 条" if allowed == 2 else "保留原待办", lines[-1])
                self.assertNotIn("磁盘结论", "".join(lines))

    def test_wrong_owner_is_blocked_even_if_policy_returns_a_grant(self):
        from .read_outbox import GRANT

        reader = Mock()
        policy = Policies(guard_read=Mock(return_value=GRANT), read_report=reader,
                          deliver_read=lambda key, mark, read, send, finish: read(mark))
        with self.assertRaisesRegex(ValueError, "不应放行"):
            play(policy, "outbox-guard-owner")
        reader.assert_not_called()

    def test_receiver_distinguishes_identity_and_payload(self):
        receiver = Receiver(lose_ack=True)
        key = ("m4", "b")
        with self.assertRaises(TimeoutError):
            receiver.receive(key, DISK.bookmark, "甲")
        self.assertEqual(receiver.receive(key, NETWORK.bookmark, "甲"), "conflict")
        self.assertEqual(receiver.receive(key, DISK.bookmark, "甲"), "duplicate")
        self.assertEqual(receiver.receive(("m5", "b"), DISK.bookmark, "甲"), "accepted")
        self.assertEqual(len(receiver.records), 2)

    def test_finish_requires_exact_snapshot(self):
        with inbox() as path, closing(sqlite3.connect(path)) as db:
            create_outbox(db)
            with db:
                db.execute("INSERT INTO read_outbox VALUES ('m4','b','d7',4,2,2)")
                db.execute("INSERT INTO read_outbox VALUES ('m5','b','d7',4,2,2)")
            self.assertFalse(finish_read(path, ("m4", "b"), NETWORK.bookmark))
            self.assertTrue(finish_read(path, ("m4", "b"), DISK.bookmark))
            self.assertFalse(finish_read(path, ("m4", "b"), DISK.bookmark))
            self.assertEqual(pending(db), (("m5", "b", "d7", 4, 2, 2),))

    def test_first_delivery_accepted(self):
        def accepted(key, mark, read, send, finish):
            self.assertEqual(send(key, mark, read(mark).body), "accepted")
            self.assertTrue(finish(key, mark))
            return "done"

        policy = Policies(deliver_read=accepted, read_report=Mock(return_value=Reading(4, 2, "磁盘结论", None)))
        self.assertIn("剩余待办 0 条", play(policy, "outbox-send-ok")[-1])

    def test_sender_reopens_original_page_after_timeout(self):
        def first(key, mark, read, send, finish):
            page = read(mark)
            with self.assertRaises(TimeoutError):
                send(key, mark, page.body)
            return "retry"

        def second(key, mark, read, send, finish):
            self.assertEqual(send(key, mark, read(mark).body), "duplicate")
            self.assertTrue(finish(key, mark))
            return "done"

        steps = iter([first, second])
        reader = Mock(return_value=Reading(4, 2, "磁盘结论", None))
        policy = Policies(deliver_read=lambda *args: next(steps)(*args), read_report=reader)
        lines = play(policy, "outbox-send-lost")
        self.assertEqual(reader.call_count, 2)
        self.assertIn("本轮 retry，剩余待办 1 条", lines)
        self.assertIn("本轮 done，剩余待办 0 条", lines)

        def seed(db, reply, version, mark, append):
            self.assertEqual((reply, version, mark), (PICK_TWO, 1, DISK.bookmark))
            db.execute("INSERT INTO menu_log VALUES ('m4',2,'b',?,'selected')", (reply.text,))
            db.execute("INSERT INTO read_outbox VALUES ('m4','b','d7',4,2,2)")
            return "appended"

        steps = iter([first, second])
        flow = Policies(deliver_read=policy.deliver_read, read_report=reader, enqueue_read=seed, append_menu=Mock())
        self.assertEqual(play(flow, "outbox-send-flow"), lines)

    def test_missing_page_and_conflicting_body_keep_job(self):
        def missing(key, mark, read, send, finish):
            self.assertIsNone(read(mark))
            return "missing"

        def conflict(key, mark, read, send, finish):
            self.assertEqual(send(key, mark, read(mark).body), "conflict")
            return "conflict"

        for name, script, page in (("missing", missing, None), ("conflict", conflict, Reading(4, 2, "磁盘结论", None))):
            policy = Policies(deliver_read=script, read_report=Mock(return_value=page))
            self.assertIn("剩余待办 1 条", play(policy, "outbox-send-" + name)[-1])

    def test_cannot_finish_before_receipt(self):
        policy = Policies(deliver_read=lambda key, mark, read, send, finish: finish(key, mark), read_report=Mock())
        with self.assertRaisesRegex(ValueError, "尚未确认"):
            play(policy, "outbox-send-lost")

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
