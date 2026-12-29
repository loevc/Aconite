import unittest
from unittest.mock import Mock

from .notice_inbox import ROW, SAMPLE, crash_writer, prepare, receipt_scene, receive, rows
from .page_inbox import inbox
from .runtime import Policies


class NoticeInboxTests(unittest.TestCase):
    def test_exit_before_and_after_commit(self):
        with inbox() as path:
            prepare(path)
            crash_writer(path, "before")
            self.assertEqual(rows(path), [])
            crash_writer(path, "after")
            self.assertEqual(rows(path), [ROW])

    def test_reject_duplicate_write_and_early_commit(self):
        def rewrite(db, notice):
            db.execute("UPDATE notices SET done=1")
            return "duplicate"

        with inbox() as path:
            prepare(path)
            crash_writer(path, "after")
            with self.assertRaisesRegex(ValueError, "不得改写"):
                receive(path, rewrite, SAMPLE)
            self.assertEqual(rows(path), [ROW])
            with self.assertRaisesRegex(ValueError, "调用方提交"):
                receive(path, lambda db, n: db.commit(), SAMPLE)

    def test_replay_after_ack_loss(self):
        def scripted(batch, current, send):
            self.assertEqual(batch, (SAMPLE,))
            if next(first):
                with self.assertRaises(TimeoutError):
                    send(SAMPLE)
                return batch
            self.assertTrue(send(SAMPLE))
            return ()

        first = iter((True, False))
        accept = Mock(return_value="duplicate")
        policy = Policies(deliver_notices=scripted, accept_notice=accept)
        self.assertIn("duplicate", receipt_scene(policy, "trace-receipt-flow")[0])
        accept.assert_called_once()
        with self.assertRaisesRegex(ValueError, "提交断点"):
            receipt_scene(policy, "trace-receipt-before")
