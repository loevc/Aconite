import unittest
from unittest.mock import Mock, patch

from .runtime import Policies
from .model_events import PAIR, Proposal
from .tool_receipts import DIGESTS, LOG_CITE, STATUS_CITE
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

    @patch("agent_lab.tool_receipts.scripted_model")
    def test_only_window_reaches_second_turn(self, model):
        proposals = (Proposal("r2", "logs", '{"service":"api"}'), Proposal("r1", "status", '{"service":"api"}'))
        model.return_value = DIGESTS["digest-guess"][1]
        policy = Policies(event_blocks=Mock(return_value=PAIR), assemble_calls=Mock(return_value=proposals),
                          admit_proposals=Mock(return_value=CALLS), pack_receipts=Mock(return_value=STATUS_ONLY),
                          settle_receipts=Mock(return_value=(Outcome("r2", "ok", SLOW.text),
                                                              Outcome("r1", "ok", FAST.text))),
                          verify_digest=Mock(return_value=None))
        self.assertEqual(play(policy, "digest-guess"), ("拒绝草稿，未发布引用",))
        model.assert_called_once_with(wire(STATUS_ONLY), (LOG_CITE, STATUS_CITE))
        policy.verify_digest.assert_called_once_with(STATUS_ONLY, model.return_value)
        policy.verify_digest.return_value = model.return_value
        with self.assertRaisesRegex(ValueError, "可见窗口"):
            play(policy, "digest-guess")

    def test_invalid_model_turn_skips_mailbox(self):
        policy = Policies(event_blocks=Mock(return_value=PAIR), assemble_calls=Mock(side_effect=ValueError("cut")),
                          admit_proposals=Mock(), settle_receipts=Mock(), verify_digest=Mock())
        with self.assertRaisesRegex(ValueError, "cut"):
            play(policy, "digest-ok")
        policy.settle_receipts.assert_not_called()
        policy.verify_digest.assert_not_called()

    def test_approved_digest_uses_original_call_order(self):
        proposals = (Proposal("r2", "logs", '{"service":"api"}'), Proposal("r1", "status", '{"service":"api"}'))
        outcomes = (Outcome("r2", "ok", SLOW.text), Outcome("r1", "ok", FAST.text))
        visible = (Message("r2", "ok", SLOW.text), Message("r1", "ok", FAST.text))
        policy = Policies(event_blocks=Mock(return_value=PAIR), assemble_calls=Mock(return_value=proposals),
                          admit_proposals=Mock(return_value=CALLS), settle_receipts=Mock(return_value=outcomes),
                          pack_receipts=Mock(return_value=visible), verify_digest=Mock(return_value=(LOG_CITE, STATUS_CITE)))
        self.assertEqual(play(policy, "digest-ok"), ("r2 [2] 连接超时", "r1 [0] 运行中"))
        policy.verify_digest.assert_called_once_with(visible, (STATUS_CITE, LOG_CITE))
