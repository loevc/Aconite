import unittest
from unittest.mock import Mock

from .model_events import BLOCKS, SAMPLE, Event, play
from .runtime import Policies


class ModelEventTests(unittest.TestCase):
    def test_demo_keeps_read_boundaries(self):
        chunks = BLOCKS["block-split"]
        self.assertEqual(b"".join(chunks), SAMPLE)
        self.assertTrue(chunks[0].endswith(b"\r"))
        self.assertEqual(len(play(Policies(), "block-demo")), len(chunks))

    def test_input_budget_and_order(self):
        hook = Mock(return_value=(Event("a", ""), Event("b", "x:y")))
        lines = play(Policies(event_blocks=hook), "block-many")
        self.assertEqual(lines, ("Event(kind='a', data='')", "Event(kind='b', data='x:y')"))
        hook.assert_called_once_with(BLOCKS["block-many"], 2048)
