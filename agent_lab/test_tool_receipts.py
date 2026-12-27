import unittest
from unittest.mock import Mock

from .runtime import Policies
from .tool_receipts import BATCH, CALLS, FAST, MAIL, MINIMAL, SLOW, STATUS_ONLY, Message, Outcome, play, wire


class ReceiptTests(unittest.TestCase):
    def test_demo_shows_cross_turn_id_reuse(self):
        self.assertEqual(play(Policies(), "receipt-demo")[1:], ("1ms turn-6 r2", "3ms turn-7 r1", "11ms turn-7 r2"))

    def test_relative_deadline_and_order(self):
        hook = Mock(return_value=(Outcome("r2", "timeout"), Outcome("r1", "ok", FAST.text)))
        self.assertEqual(play(Policies(settle_receipts=hook), "receipt-late"), ("r2 timeout", "r1 ok 运行中"))
        hook.assert_called_once_with(BATCH, CALLS, MAIL["receipt-late"], 10)

    def test_incomplete_set_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "一一对应"):
            play(Policies(settle_receipts=Mock(return_value=())), "receipt-empty")

    def test_budget_uses_serialized_bytes(self):
        outcomes = (Outcome("r2", "ok", SLOW.text), Outcome("r1", "ok", FAST.text))
        policy = Policies(settle_receipts=Mock(return_value=outcomes), pack_receipts=Mock(return_value=STATUS_ONLY))
        lines = play(policy, "window-small")
        self.assertNotIn(SLOW.text, lines[-1])
        self.assertIn(FAST.text, lines[-1])
        policy.pack_receipts.assert_called_once_with(outcomes, len(lines[-1].encode()))
        self.assertGreater(len(wire(STATUS_ONLY)), len(wire(MINIMAL)))

    def test_do_not_convert_failure_to_omission_or_invent_text(self):
        outcomes = (Outcome("r2", "conflict"), Outcome("r1", "ok", FAST.text))
        for bad in (MINIMAL, (Message("r2", "conflict"), Message("r1", "ok", "fake"))):
            policy = Policies(settle_receipts=Mock(return_value=outcomes), pack_receipts=Mock(return_value=bad))
            with self.assertRaisesRegex(ValueError, "原始结果"):
                play(policy, "window-clash")
