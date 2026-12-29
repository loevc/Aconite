import unittest
from unittest.mock import Mock

from .latency_metrics import (LatencyBand, PercentileRange, ProbeOutcome, ProbePlan, ShardWindow,
                              TargetBounds, ThresholdCount, play)
from .latency_report import ReviewResult
from .runtime import Policies


class LatencyReportTests(unittest.TestCase):
    def test_cycle_retains_original_feedback(self):
        def replay(first, limit, audit, revise):
            second = revise(first, audit(first))
            self.assertEqual(revise(second, audit(second)), first)
            return ReviewResult("cycle", None, 2, ("spent",))

        policy = Policies(revise_latency_claim=replay)
        self.assertIn("停止", play(policy, "metrics-report-loop")[0])
        policy.revise_latency_claim = Mock(return_value=ReviewResult("cycle", None, 2, ("total",)))
        with self.assertRaisesRegex(ValueError, "初稿"):
            play(policy, "metrics-report-loop")

    def test_report_reuses_evidence_after_paid_probe(self):
        a = (LatencyBand(300_000, 90), LatencyBand(None, 0))
        b = (LatencyBand(100_000, 0), LatencyBand(500_000, 10), LatencyBand(None, 0))
        refined = ShardWindow("b", 10, (b[0], LatencyBand(300_000, 5), LatencyBand(500_000, 5), b[-1]))
        merged = (LatencyBand(300_000, 95), LatencyBand(None, 5))
        before = TargetBounds("unknown", 95, 90, 100, ("b",))
        after = TargetBounds("met", 95, 95, 95)

        def execute(rows, plan, limit, costs, budget, probe, refine):
            self.assertEqual((plan.sources, costs["b"], budget), (("b",), 3, 3))
            updated = refine(rows[1], (probe("b", limit),))
            return ProbeOutcome((rows[0], updated), 3)

        def replay(first, limit, audit, revise):
            final = revise(first, audit(first))
            return ReviewResult("approved", final, 1, audit(final))

        policy = Policies(normalize_latency=Mock(side_effect=[a, b]),
                          bound_latency_target=Mock(side_effect=[before, after]),
                          plan_latency_probes=Mock(return_value=ProbePlan(("b",), 3, 10)),
                          refine_latency_window=Mock(return_value=refined), execute_latency_plan=execute,
                          merge_latency_shards=Mock(return_value=merged),
                          locate_percentile=Mock(return_value=PercentileRange(95, None, 300_000)),
                          check_latency_target=Mock(return_value="met"),
                          audit_latency_claim=Mock(side_effect=[("spent",), ()]), revise_latency_claim=replay)
        self.assertIn("达标", play(policy, "metrics-report-flow")[-1])
        policy.refine_latency_window.assert_called_once_with(ShardWindow("b", 10, b),
                                                            (ThresholdCount("b", 300_000, 5),))
        policy.locate_percentile.assert_called_once_with(merged, 9500)
        first, second = policy.audit_latency_claim.call_args_list
        self.assertEqual(first.args[:-1], second.args[:-1])
        self.assertEqual(first.args[0].windows[1], refined)
        self.assertEqual(first.args[1], after)
        self.assertEqual((first.args[-1].spent, second.args[-1].spent), (0, 3))
        with self.assertRaisesRegex(ValueError, "只允许"):
            policy.check_latency_target.call_args.args[-1]("fleet", 300_000)
