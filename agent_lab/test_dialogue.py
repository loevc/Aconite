"""对话演练使用固定回调，不依赖学员答案。"""

import json
import unittest
from unittest.mock import Mock

from .dialogue import CALLS, RESULTS, NOISY, SYSTEM, Message, play
from .runtime import Policies


class DialogueTest(unittest.TestCase):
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
