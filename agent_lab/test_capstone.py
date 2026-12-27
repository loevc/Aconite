from dataclasses import replace
import unittest
from unittest.mock import Mock

from .capstone import DRAFT, PRIOR, READING, TICKET, TURN, play
from .runtime import Policies


class CapstoneTests(unittest.TestCase):
    def test_demo_exposes_stale_value(self):
        self.assertIn("'percent': 100", play(Policies(), "disk-draft-demo")[-1])

    def test_renders_selected_evidence(self):
        hook = Mock(return_value=READING)
        lines = play(Policies(verify_disk=hook), "disk-grounded")
        hook.assert_called_once_with(TICKET, TURN, (PRIOR, READING), DRAFT)
        self.assertIsNot(hook.call_args.args[-1], DRAFT)
        self.assertIn("42%。来源 direct，调用 req-2", lines[0])

    def test_rejection_does_not_quote_draft(self):
        lines = play(Policies(verify_disk=Mock(return_value=None)), "disk-stale")
        self.assertNotIn("100", lines[0])
        self.assertIn("无法确认", lines[0])

    def test_invented_evidence_is_rejected(self):
        policy = Policies(verify_disk=Mock(return_value=replace(READING, percent=88)))
        with self.assertRaisesRegex(ValueError, "实际读数"):
            play(policy, "disk-grounded")
