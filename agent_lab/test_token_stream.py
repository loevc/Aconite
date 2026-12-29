import unittest
from unittest.mock import Mock

from .runtime import Policies
from .token_stream import (GenerationReceipt, StreamObservation, StreamUsage, UsageRecord,
                           UsageUpdate, delta_scene, drain_scene, meter_scene, scripted_stream)


class TokenStreamTests(unittest.TestCase):
    def test_delta_replay_keeps_final_record(self):
        estimate = UsageRecord("gen-7", StreamUsage(30, 10, 0), False)
        final = UsageRecord("gen-7", StreamUsage(35, 0, 5), True)
        unchanged = UsageUpdate(final, 0, 0)
        for case in ("replay", "flow", "conflict"):
            with self.subTest(case=case):
                reconcile = Mock(side_effect=[UsageUpdate(estimate, 30, 0), UsageUpdate(final, 5, 5),
                                              unchanged, unchanged, ValueError()])
                meter = Mock(side_effect=[estimate.usage, final.usage])
                policy = Policies(reconcile_usage=reconcile, meter_stream=meter)
                self.assertTrue(delta_scene(policy, "trace-ledger-delta-" + case))
                self.assertEqual(reconcile.call_args_list[3].args, (final, estimate))
                self.assertEqual(reconcile.call_count, 5 if case == "conflict" else 4)
                self.assertEqual(meter.call_count, 2 if case == "flow" else 0)

    def test_full_amount_is_not_a_delta(self):
        def gross(current, incoming):
            return UsageUpdate(incoming, incoming.usage.charged, incoming.usage.released)

        with self.assertRaisesRegex(ValueError, "增量"):
            delta_scene(Policies(reconcile_usage=gross), "trace-ledger-delta-replay")

    def test_meter_distinguishes_delivery_failure_and_cancel(self):
        def disconnect(stream, limit, emit):
            with stream as source:
                self.assertTrue(emit(next(source)))
                emit(next(source))

        for case, reason, ack in (("flow", "error", 1), ("cancel", "cancel", 2)):
            with self.subTest(case=case):
                meter = Mock(side_effect=[StreamUsage(30, 10, 0), StreamUsage(35, 0, 5)])
                policy = Policies(meter_stream=meter, drain_tokens=disconnect)
                self.assertEqual(len(meter_scene(policy, "trace-meter-" + case)), 2)
                first, second = meter.call_args_list
                self.assertEqual(first.args[1:], (StreamObservation("gen-7", reason, 2, ack), None))
                self.assertEqual(second.args[:2], first.args[:2])
                self.assertEqual(second.args[2], GenerationReceipt("gen-7", 3))

    def test_meter_rejects_wrong_request_and_premature_release(self):
        meter = Mock(side_effect=[StreamUsage(30, 10, 0), StreamUsage(35, 0, 5), ValueError()])
        self.assertIn("拒绝", meter_scene(Policies(meter_stream=meter), "trace-meter-late")[-1])
        self.assertEqual(meter.call_args.args[2].request, "gen-6")
        refund = Mock(return_value=StreamUsage(25, 0, 15))
        with self.assertRaisesRegex(ValueError, "确认量"):
            meter_scene(Policies(meter_stream=refund), "trace-meter-cancel")

    def test_stream_closes_on_consumer_error(self):
        events = []
        with self.assertRaises(BrokenPipeError):
            with scripted_stream(events, ("甲", "乙")) as source:
                self.assertEqual(next(source), "甲")
                raise BrokenPipeError()
        self.assertEqual(events, ["open", "pull", "close"])
        self.assertEqual(list(source), [])

    def test_stop_and_limit_have_distinct_reasons(self):
        def replay(stream, limit, emit):
            with stream as source:
                self.assertTrue(emit(next(source)))
                self.assertEqual(emit(next(source)), limit == 2)
                return "limit" if limit == 2 else "cancel"

        policy = Policies(drain_tokens=replay)
        self.assertIn("cancel", drain_scene(policy, "trace-drain-stop")[-1])
        self.assertIn("limit", drain_scene(policy, "trace-drain-limit")[-1])

    def test_prefetch_rejected(self):
        def eager(stream, limit, emit):
            with stream as source:
                tokens = list(source)
                emit(tokens[0])
                emit(tokens[1])
                return "cancel"

        with self.assertRaisesRegex(ValueError, "多余拉取"):
            drain_scene(Policies(drain_tokens=eager), "trace-drain-stop")

    def test_third_pull_and_outer_resource_order(self):
        def three(stream, limit, emit):
            with stream as source:
                for _ in range(3):
                    self.assertTrue(emit(next(source)))
                return "limit"

        def launch(scope, tokens, hint, limits, pin, budget, generate):
            with pin(scope, tokens, hint) as hit:
                return "admit", generate(tokens, hit, budget(len(tokens), hit, limits))

        policy = Policies(drain_tokens=three, launch_prefill=launch)
        self.assertIn("超时", drain_scene(policy, "trace-drain-error")[0])
        self.assertTrue(drain_scene(policy, "trace-drain-flow")[0].endswith("close → release"))
