import unittest
from unittest.mock import Mock

from .model_events import BLOCKS, PAIR, SAMPLE, Event, Proposal, encode, play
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

    def test_sample_transport_and_handoff(self):
        chunks = encode(PAIR)
        self.assertTrue(all(len(chunk) <= 13 for chunk in chunks))
        self.assertEqual(b"".join(chunks).count(b"\n\n"), len(PAIR))
        self.assertEqual(play(Policies(), "calls-demo")[-1], "done []")
        policy = Policies(event_blocks=Mock(return_value=PAIR),
                          assemble_calls=Mock(return_value=(Proposal("r2", "logs", "{}"),)))
        self.assertEqual(play(policy, "calls-interleave"), ("r2 logs {}",))
        policy.event_blocks.assert_called_once_with(chunks, 2048)
        policy.assemble_calls.assert_called_once_with(PAIR)

    def test_framing_error_aborts_before_assembly(self):
        policy = Policies(event_blocks=Mock(side_effect=ValueError("truncated")), assemble_calls=Mock())
        with self.assertRaisesRegex(ValueError, "truncated"):
            play(policy, "calls-interleave")
        policy.assemble_calls.assert_not_called()
