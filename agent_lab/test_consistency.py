from unittest import TestCase
from unittest.mock import Mock

from .consistency import BATCHES, CACHES, FRESH, MIXED, NEW, TOOLS, play
from .runtime import Policies


class ConsistencyTests(TestCase):
    def test_cache_inputs_and_display(self):
        for case, kept, names in (("reuse-boot", FRESH[2:], "disk"),
                                  ("reuse-duplicate", FRESH, "status,logs,disk"),
                                  ("reuse-conflict", FRESH[:2], "status,logs")):
            hook = Mock(return_value=kept)
            self.assertEqual(play(Policies(reuse_reads=hook), case), ("reuse=" + names,))
            hook.assert_called_once_with(TOOLS, CACHES[case], NEW)

    def test_cache_guard(self):
        for bad in (MIXED, FRESH, FRESH[2:] * 2):
            with self.assertRaises(ValueError):
                play(Policies(reuse_reads=Mock(return_value=bad)), "reuse-boot")

    def test_retry_uses_second_round_only(self):
        def two_rounds(tools, budget, fetch, judge):
            self.assertEqual((tools, budget), (TOOLS, 6))
            self.assertEqual(judge(fetch(), tools), "retry")
            last = fetch()
            self.assertEqual(judge(last, tools), "accept")
            return last

        policy = Policies(batch_state=Mock(side_effect=["retry", "accept"]), retry_batch=two_rounds)
        lines = play(policy, "read-retry")
        self.assertEqual(lines[0], "rounds=2 remaining=0")
        self.assertTrue(all("boot2" in line for line in lines[1:]))

    def test_budget_and_stale_result_guard(self):
        def stale(tools, budget, fetch, judge):
            first = fetch()
            fetch()
            return first

        policy = Policies(batch_state=Mock(), retry_batch=stale)
        with self.assertRaisesRegex(ValueError, "预算"):
            play(policy, "read-tight")
        with self.assertRaisesRegex(ValueError, "最后一轮"):
            play(policy, "read-retry")

    def test_demo_exposes_revision_reuse(self):
        lines = play(Policies(), "read-demo")
        self.assertEqual(len(lines), 8)
        self.assertIn("boot1/7", lines[1])
        self.assertIn("boot2/7", lines[3])
        self.assertTrue(all("boot2/7" in line for line in lines[5:]))

    def test_each_snapshot_reaches_hook(self):
        for case, batch in BATCHES.items():
            hook = Mock(return_value="accept" if case == "read-steady" else "retry")
            self.assertEqual(play(Policies(batch_state=hook), case)[-1], hook.return_value)
            hook.assert_called_once_with(batch, TOOLS)
        with self.assertRaises(ValueError):
            play(Policies(batch_state=Mock(return_value=True)), "read-change")
