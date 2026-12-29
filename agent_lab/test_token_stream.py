import unittest

from .runtime import Policies
from .token_stream import drain_scene, scripted_stream


class TokenStreamTests(unittest.TestCase):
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
