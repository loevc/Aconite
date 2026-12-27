import unittest
from unittest.mock import Mock, patch

from .model_events import ALLOWED, BATCHES, BLOCKS, LOG, PAIR, PRICES, SAMPLE, STATUS, WORKER
from .model_events import Call, Event, Proposal, encode, play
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

    def test_offline_batch_in_open_order(self):
        proposals = (Proposal("r2", "logs", '{"service":"api"}'), Proposal("r1", "status", '{"service":"api"}'))
        policy = Policies(event_blocks=Mock(return_value=PAIR), assemble_calls=Mock(return_value=proposals),
                          admit_proposals=Mock(return_value=(Call("r2", LOG), Call("r1", STATUS))))
        self.assertEqual(play(policy, "proposals-ok"), ("r2 api/logs → 发现连接超时", "r1 api/status → 运行中"))
        policy.admit_proposals.assert_called_once_with(proposals, PRICES, ALLOWED, 3)

    @patch("agent_lab.model_events.sample")
    def test_batch_failure_has_no_partial_reads(self, sample):
        proposals = (Proposal("r2", "logs", '{"service":"api"}'), Proposal("r1", "status", '{"service":"worker"}'))
        for case, target in (("proposals-denied", WORKER), ("proposals-tight", STATUS)):
            policy = Policies(event_blocks=Mock(return_value=BATCHES[case][0]),
                              assemble_calls=Mock(return_value=proposals),
                              admit_proposals=Mock(return_value=(Call("r2", LOG), Call("r1", target))))
            with self.assertRaises(ValueError):
                play(policy, case)
            sample.assert_not_called()

    def test_second_argument_only_is_replaced(self):
        events, _ = BATCHES["proposals-duplicate"]
        self.assertEqual(events[:3] + events[4:], PAIR[:3] + PAIR[4:])
        self.assertEqual(events[3].data.count("service"), 2)
