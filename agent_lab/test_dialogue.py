"""对话演练使用固定回调，不依赖学员答案。"""

import json
import unittest
from unittest.mock import Mock

from src.aconite.llm.response import DoneReason

from .dialogue import CALLS, RESULTS, NOISY, SYSTEM, Message, Usage, offline_reply, play
from .runtime import Policies


class DialogueTest(unittest.TestCase):
    def test_meter_receives_truncated_response_even_when_not_accepted(self):
        policy = Policies(decode=Mock(return_value="status"), trim=Mock(return_value=0),
                          messages=Mock(return_value=()), correlate=Mock(return_value=()),
                          accept=Mock(side_effect=["status", ValueError()]),
                          usage=Mock(return_value=Usage(0, 8, ())))
        lines = play(policy, "usage-cut")
        first, last = policy.usage.call_args.args[0]
        self.assertEqual(first.done_reason, DoneReason.STOP)
        self.assertEqual(last.done_reason, DoneReason.LENGTH)
        self.assertEqual(last.output_tokens, 4)
        self.assertEqual(lines[-1], "模型回合无效")
        self.assertEqual(policy.decode.call_count, 1)

    def test_missing_input_stat_survives_parsing(self):
        reply = offline_reply((), "usage-missing", 2)
        self.assertIsNone(reply.input_tokens)
        self.assertEqual(reply.output_tokens, 4)

    def test_real_parser_reads_recorded_stop_reasons(self):
        view = (Message("tool", "stopped", "call-1", "status"),)
        for case, reason in (("model-loop", DoneReason.STOP), ("model-length", DoneReason.LENGTH),
                             ("model-unknown", DoneReason.UNKNOWN)):
            reply = offline_reply(view, case, 2)
            self.assertEqual(reply.done_reason, reason)
            self.assertEqual(json.loads(reply.content), {"tool": "logs"})
        self.assertEqual(offline_reply(view, "model-switch", 2).model_name, "other")

    def test_invalid_turn_never_reaches_decoder(self):
        policy = Policies(decode=Mock(return_value="status"), trim=Mock(return_value=0),
                          messages=Mock(side_effect=[(), (Message("tool", "stopped", "call-1", "status"),)]),
                          correlate=Mock(return_value=()), accept=Mock(side_effect=["first", ValueError()]))
        lines = play(policy, "model-length")
        policy.decode.assert_called_once_with("first")
        self.assertEqual(lines[-2:], ("调用顺序 ['status']", "模型回合无效"))
        self.assertIn("响应 lab length", lines)

    def test_model_uses_rendered_view_not_hidden_events(self):
        policy = Policies(decode=Mock(side_effect=["status", None]), trim=Mock(return_value=0),
                          messages=Mock(side_effect=[(), (Message("tool", "100%", "x", "disk"),)]),
                          correlate=Mock(return_value=()), accept=Mock(side_effect=["first", "second"]))
        play(policy, "model-loop")
        self.assertEqual(json.loads(policy.accept.call_args.args[0].content), {"finish": True})

    def test_trim_before_rendering_preserves_complete_tool_batch(self):
        policy = Policies(correlate=Mock(return_value=RESULTS[::-1]), trim=Mock(return_value=1),
                          messages=Mock(return_value=()))
        play(policy, "trim")
        policy.trim.assert_called_once_with((5, 8), 5, 4, 17)
        turns = policy.messages.call_args.args[2]
        self.assertEqual(len(turns), 1)
        self.assertEqual(turns[0].results, RESULTS[::-1])

    def test_cannot_drop_latest_or_overspend(self):
        for index in (0, 1, 2, -1, True):
            policy = Policies(correlate=Mock(return_value=RESULTS[::-1]), trim=Mock(return_value=index),
                              messages=Mock())
            self.assertEqual(play(policy, "too-large"), ("上下文超额，未提交推理",))
            policy.messages.assert_not_called()

    def test_log_payload_remains_one_serialized_message(self):
        policy = Policies(correlate=Mock(side_effect=lambda calls, results: results[::-1]),
                          messages=Mock(return_value=(Message("tool", NOISY, "c2", "logs"),)))
        lines = play(policy, "noisy-log")
        self.assertEqual(len(lines), 1)
        self.assertNotIn("\n", lines[0])
        self.assertEqual(json.loads(lines[0])["content"], NOISY)
        system, _, turns = policy.messages.call_args.args
        self.assertEqual(system, SYSTEM)
        self.assertEqual(turns[0].results[0].text, NOISY)

    def test_bad_results_stop_before_prompt_building(self):
        policy = Policies(correlate=Mock(side_effect=ValueError), messages=Mock())
        play(policy, "messages")
        policy.messages.assert_not_called()

    def test_input_order_differs_from_output_order(self):
        policy = Policies(correlate=Mock(return_value=RESULTS[::-1]))
        lines = play(policy, "reorder")
        policy.correlate.assert_called_once_with(CALLS, RESULTS)
        self.assertEqual(lines, ("c2 logs no space", "c1 disk 100%"))

    def test_invalid_batch_has_no_partial_output(self):
        for case, size in (("orphan", 3), ("swapped", 2)):
            policy = Policies(correlate=Mock(side_effect=ValueError("private")))
            self.assertEqual(play(policy, case), ("整批观察被拒绝",))
            self.assertEqual(len(policy.correlate.call_args.args[1]), size)
