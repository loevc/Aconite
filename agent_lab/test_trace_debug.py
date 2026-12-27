from unittest import TestCase
from unittest.mock import Mock

from .runtime import Policies
from .trace_debug import TRACE, Check, play, replay


class TraceDebugTests(TestCase):
    def test_cache_verification_replays_selected_and_full_traces(self):
        hook = Mock(side_effect=["good", "swap", "good", "good", "other", "swap", "good", "swap"])
        policy = Policies(fingerprint=Mock(return_value=Check("e", "refs", "ok")),
                          shortest_trace=Mock(return_value=("a", "e")), review_key=hook)
        self.assertEqual(play(policy, "cache-verify"),
                         ("keep=a,e", "short hits=0 failed=none", "full hits=0 failed=none",
                          "delayed hits=0 failed=none"))
        self.assertEqual(hook.call_count, 8)
        self.assertEqual(hook.call_args_list[1].args[-1].refs, (6, 3))

    def test_cache_hit_does_not_imply_success(self):
        policy = Policies(review_key=Mock(return_value="shared"))
        self.assertEqual(play(policy, "cache-repeat"), ("hits=1 failed=none",))
        for case in ("cache-direct", "cache-delayed"):
            self.assertEqual(play(policy, case), ("hits=1 failed=e",))
        policy.review_key.return_value = []
        with self.assertRaises(ValueError):
            play(policy, "cache-direct")

    def test_version_changes_reach_key_hook(self):
        hook = Mock(side_effect=["first", "second", "third"])
        self.assertEqual(play(Policies(review_key=hook), "cache-version"), ("hits=0 failed=none",))
        self.assertEqual([c.args[:2] for c in hook.call_args_list],
                         [("snapshot-1", 1), ("snapshot-2", 1), ("snapshot-1", 2)])

    def test_algorithms_receive_same_initial_trace_with_separate_counts(self):
        failure = Check("e", "refs", "ok")
        policy = Policies(fingerprint=Mock(return_value=failure),
                          shrink_trace=Mock(return_value=tuple("bce")),
                          shortest_trace=Mock(return_value=tuple("ae")))
        self.assertEqual(play(policy, "shortest-compare"),
                         ("greedy keep=b,c,e replays=2", "exact keep=a,e replays=2"))
        for hook in (policy.shrink_trace, policy.shortest_trace):
            self.assertEqual(hook.call_args.args[0], tuple("abcde"))
        self.assertEqual(policy.fingerprint.call_count, 4)
        self.assertEqual(replay((TRACE[0], TRACE[-1]))[-1], failure)

    def test_delayed_requires_both_enqueue_and_flush(self):
        short = (TRACE[1], TRACE[2], TRACE[4])
        self.assertEqual(replay(short)[-1], Check("e", "refs", "ok"))
        for i in range(3):
            self.assertTrue(all(r.actual == r.expected for r in replay(short[:i] + short[i + 1:])))

    def test_reducer_replays_only_unique_subsequences(self):
        failure = Check("e", "refs", "ok")

        def scripted(keys, test):
            self.assertEqual(keys, tuple("abcde"))
            self.assertTrue(test(tuple("bce")))
            self.assertTrue(test(tuple("bce")))
            self.assertFalse(test(("e",)))
            return tuple("bce")

        policy = Policies(fingerprint=Mock(side_effect=[failure, failure, None]), shrink_trace=scripted)
        self.assertEqual(play(policy, "shrink-warm"), ("keep=b,c,e", "replays=3"))
        policy.fingerprint.assert_any_call((failure,))

    def test_no_failure_needs_no_reduction(self):
        policy = Policies(fingerprint=Mock(return_value=None), shrink_trace=Mock())
        self.assertEqual(play(policy, "shrink-cold"), ("pass",))
        policy.shrink_trace.assert_not_called()

    def test_reordered_or_different_failure_is_rejected(self):
        for bad in (("e", "a"), ("a", "a"), ("d",)):
            policy = Policies(fingerprint=Mock(side_effect=[Check("e", "refs", "ok"), Check("d", "amount", "ok")]),
                              shrink_trace=Mock(return_value=bad))
            with self.assertRaises(ValueError):
                play(policy, "shrink-warm")

    def test_warm_and_cold_are_isolated(self):
        self.assertEqual(replay(TRACE)[-1], Check("e", "refs", "ok"))
        self.assertEqual(replay(TRACE[-1:]), (Check("e", "refs", "refs"),))
        self.assertEqual(replay(TRACE[1:])[-1], Check("e", "refs", "ok"))
        self.assertEqual(replay((TRACE[1], TRACE[-1]))[-1].actual, "refs")
        self.assertEqual(replay(()), ())

    def test_fingerprint_receives_only_reviews(self):
        hook = Mock(return_value=Check("e", "refs", "ok"))
        self.assertEqual(play(Policies(fingerprint=hook), "trace-delayed"), ("first=e refs->ok",))
        hook.assert_called_once_with((Check("d", "amount", "amount"), Check("e", "refs", "ok")))
        self.assertIn("trace-cold e expected=refs actual=refs", play(Policies(), "trace-demo"))
