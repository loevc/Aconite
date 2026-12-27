import unittest
from unittest.mock import Mock

from .runtime import Policies
from .tool_receipts import BATCH, CALLS, FAST, MAIL, Outcome, play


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
