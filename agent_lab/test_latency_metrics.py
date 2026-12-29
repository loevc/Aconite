import unittest
from unittest.mock import Mock

from .latency_metrics import (LatencyBand, PercentileRange, ProbeOutcome, ProbePlan, ShardWindow,
                              TargetBounds, play, read_latency)
from .runtime import Policies


class LatencyMetricTests(unittest.TestCase):
    def test_audit_revises_counts_without_changing_verdict(self):
        bounds = TargetBounds("met", 95, 95, 99, ("b",))
        assess = Mock(return_value=bounds)
        audit = Mock(side_effect=[("range", "evidence"), ()])
        policy = Policies(bound_latency_target=assess, audit_latency_claim=audit)
        self.assertIn("95 至 99", play(policy, "metrics-audit-flow")[-1])
        first, second = audit.call_args_list
        outcome, result, bp, limit, draft = first.args
        assess.assert_called_once_with(outcome.windows, bp, limit)
        self.assertIs(result, bounds)
        self.assertEqual(outcome.timeouts, ("b",))
        self.assertEqual(first.args[:-1], second.args[:-1])
        revised = second.args[-1]
        self.assertEqual(draft.verdict, revised.verdict)
        self.assertEqual((draft.maximum, revised.maximum), (95, 99))
        self.assertEqual(dict(revised.evidence)["b"], "timeout")

    def test_audit_cannot_ignore_missing_timeout_or_reject_correction(self):
        for answers, message in (([("range",)], "遗漏"), ([("range", "evidence"), ("evidence",)], "修订稿")):
            policy = Policies(audit_latency_claim=Mock(side_effect=answers))
            with self.assertRaisesRegex(ValueError, message):
                play(policy, "metrics-audit-overclaim")

    def test_timeout_is_charged_and_other_evidence_survives(self):
        def replay(rows, plan, limit, costs, budget, probe, refine):
            self.assertEqual((plan.sources, costs, budget), (("b", "c"), {"b": 2, "c": 3}, 5))
            with self.assertRaises(TimeoutError):
                probe("b", limit)
            updated = refine(rows[2], (probe("c", limit),))
            return ProbeOutcome((*rows[:2], updated), 5, ("b",))

        policy = Policies(execute_latency_plan=replay)
        lines = play(policy, "metrics-run-timeout")
        policy.bound_latency_target = Mock(side_effect=[
            TargetBounds("unknown", 95, 90, 100, ("b", "c")), TargetBounds("met", 95, 95, 99, ("b",))])
        policy.plan_latency_probes = Mock(return_value=ProbePlan(("b", "c"), 5, 10))
        updated = ShardWindow("c", 6, (LatencyBand(300_000, 5), LatencyBand(None, 1)))
        policy.refine_latency_window = Mock(return_value=updated)
        self.assertEqual(play(policy, "metrics-run-flow")[:-1], lines)
        before, after = policy.bound_latency_target.call_args_list
        self.assertEqual(after.args[0], (*before.args[0][:2], updated))
        self.assertEqual(policy.refine_latency_window.call_args.args[1][0].count, 5)

    def test_timeout_cannot_cancel_remaining_probes(self):
        def stop(rows, plan, limit, costs, budget, probe, refine):
            with self.assertRaises(TimeoutError):
                probe("b", limit)
            return ProbeOutcome(rows, 2, ("b",))

        with self.assertRaisesRegex(ValueError, "仍需查询"):
            play(Policies(execute_latency_plan=stop), "metrics-run-timeout")

    def test_refinement_checks_replies_against_each_other(self):
        refine = Mock(side_effect=ValueError("冲突"))
        policy = Policies(refine_latency_window=refine)
        self.assertIn("单调性", play(policy, "metrics-refine-conflict")[0])
        window, replies = refine.call_args.args
        self.assertEqual([r.limit_us for r in replies], [300_000, 400_000])
        self.assertEqual([r.count for r in replies], [95, 94])
        self.assertTrue(all(window.bands[0].count <= r.count <= window.total for r in replies))
        refine.side_effect = None
        with self.assertRaisesRegex(ValueError, "减少"):
            play(policy, "metrics-refine-conflict")

    def test_refinement_feeds_new_bands_back_to_assessment(self):
        before = TargetBounds("unknown", 95, 89, 100, ("a/w7", "b/w7"))
        after = TargetBounds("met", 95, 95, 99, ("b/w7",))
        assess = Mock(side_effect=[before, after])
        plan = Mock(return_value=ProbePlan(("a/w7",), 4, 7))
        updated = ShardWindow("a/w7", 96, (LatencyBand(100_000, 89), LatencyBand(300_000, 6),
                                           LatencyBand(500_000, 1), LatencyBand(None, 0)))
        refine = Mock(return_value=updated)
        policy = Policies(bound_latency_target=assess, plan_latency_probes=plan,
                          refine_latency_window=refine)
        self.assertIn("95 至 99", play(policy, "metrics-refine-flow")[0])
        original, replies = refine.call_args.args
        self.assertEqual(replies[0], replies[1])
        self.assertEqual(replies[0].source, original.source)
        first, second = assess.call_args_list
        self.assertEqual(plan.call_args.args[:2], (first.args[0], before))
        self.assertEqual(first.args[0][0], original)
        self.assertEqual(second.args[0], (updated, first.args[0][1]))

    def test_probe_plan_rechecks_after_both_replies(self):
        before = TargetBounds("unknown", 95, 79, 100, ("a", "b", "c"))
        after = TargetBounds("breach", 95, 85, 94, ("a",))
        assess = Mock(side_effect=[before, after])
        plan = Mock(side_effect=[ProbePlan(("b", "c"), 6, 12), ProbePlan()])
        policy = Policies(bound_latency_target=assess, plan_latency_probes=plan)
        self.assertIn("停止补查", play(policy, "metrics-plan-flow")[-1])
        first, last = assess.call_args_list
        self.assertEqual(first.args[1:], (9500, 300_000))
        self.assertEqual(first.args[0][0], last.args[0][0])
        self.assertEqual([r.bands for r in first.args[0][1:]], [None, None])
        self.assertEqual([r.bands[0].count for r in last.args[0][1:]], [6, 0])
        costs = {"a": 4, "b": 3, "c": 3}
        self.assertEqual(plan.call_args_list[0].args, (first.args[0], before, 300_000, costs, 6))
        self.assertEqual(plan.call_args_list[1].args, (last.args[0], after, 300_000, costs, 4))

    def test_probe_plan_rejects_greedy_choice(self):
        plan = Mock(return_value=ProbePlan(("a",), 4, 9))
        with self.assertRaisesRegex(ValueError, "区间宽度"):
            play(Policies(plan_latency_probes=plan), "metrics-plan-budget")

    def test_late_shard_changes_verdict_without_resolving_every_band(self):
        a = (LatencyBand(100_000, 94), LatencyBand(500_000, 2), LatencyBand(None, 0))
        b = (LatencyBand(300_000, 1), LatencyBand(None, 3))
        normalize = Mock(side_effect=[a, b])
        assess = Mock(side_effect=[TargetBounds("unknown", 95, 94, 100, ("a/w7", "b/w7")),
                                   TargetBounds("met", 95, 95, 97, ("a/w7",))])
        policy = Policies(normalize_latency=normalize, bound_latency_target=assess)
        self.assertIn("95 至 97", play(policy, "metrics-missing-flow")[-1])
        before, after = assess.call_args_list
        self.assertEqual(before.args[1:], (9500, 300_000))
        self.assertEqual(before.args[0][0], after.args[0][0])
        self.assertEqual(before.args[0][1].total, 4)
        self.assertIsNone(before.args[0][1].bands)
        self.assertEqual(after.args[0][1].bands, b)
        self.assertEqual([c.args[0].source for c in normalize.call_args_list], ["a/w7", "b/w7"])

    def test_missing_shard_can_leave_three_different_outcomes(self):
        assess = Mock(side_effect=[TargetBounds("unknown", 95, 94, 98, ("b/w7",)),
                                   TargetBounds("met", 95, 95, 99, ("b/w7",)),
                                   TargetBounds("breach", 95, 90, 94, ("b/w7",))])
        policy = Policies(bound_latency_target=assess)
        self.assertTrue(play(policy, "metrics-missing-edge"))
        self.assertEqual([c.args[0][0].bands[0].count for c in assess.call_args_list], [94, 95, 90])
        assess.side_effect = [TargetBounds("met", 92, 94, 94)]
        with self.assertRaisesRegex(ValueError, "95"):
            play(policy, "metrics-missing-edge")

    def test_shard_flow_uses_query_rank_after_deduplication(self):
        left = (LatencyBand(100_000, 96), LatencyBand(500_000, 0), LatencyBand(None, 0))
        right = (LatencyBand(100_000, 0), LatencyBand(1_000_000, 4), LatencyBand(None, 0))
        merged = (LatencyBand(100_000, 96), LatencyBand(None, 4))
        normalize = Mock(side_effect=[left, right])
        merge = Mock(return_value=merged)
        locate = Mock(return_value=PercentileRange(95, None, 100_000))
        policy = Policies(normalize_latency=normalize, merge_latency_shards=merge, locate_percentile=locate)
        lines = play(policy, "metrics-shard-flow")
        self.assertIn("[0, 100 ms]", lines[-1])
        self.assertEqual([c.args[0].total for c in normalize.call_args_list], [96, 4])
        manifest, callbacks = merge.call_args.args
        self.assertEqual(manifest, ("a/w7", "b/w7"))
        self.assertEqual([row.bands for row in callbacks], [right, left, right])
        locate.assert_called_once_with(merged, 9500)
        self.assertEqual(play(policy, "metrics-shard-replay"), lines[:1])

    def test_replayed_slow_shard_cannot_inflate_tail(self):
        merge = Mock(return_value=(LatencyBand(100_000, 96), LatencyBand(None, 8)))
        with self.assertRaisesRegex(ValueError, "重复回调"):
            play(Policies(merge_latency_shards=merge), "metrics-shard-replay")

    def test_only_interior_target_spends_a_probe(self):
        bands = (LatencyBand(100_000, 80), LatencyBand(500_000, 16),
                 LatencyBand(1_000_000, 3), LatencyBand(None, 1))
        interval = PercentileRange(95, 100_000, 500_000)
        limits = []

        def check(source, rows, target, limit, probe):
            self.assertEqual((source, rows, target), (read_latency().source, bands, interval))
            limits.append(limit)
            if limit == 300_000:
                self.assertEqual(probe(source, limit).count, 94)
            return {100_000: "breach", 500_000: "met", 300_000: "breach"}[limit]

        policy = Policies(normalize_latency=Mock(return_value=bands),
                          locate_percentile=Mock(return_value=interval), check_latency_target=check)
        self.assertIn("超过 300 ms", play(policy, "metrics-target-flow")[-1])
        policy.locate_percentile.assert_called_once_with(bands, 9500)
        self.assertEqual(limits, [100_000, 500_000, 300_000])
        policy.check_latency_target = Mock(side_effect=["breach", "met", "breach"])
        with self.assertRaisesRegex(ValueError, "补查一次"):
            play(policy, "metrics-target-flow")

    def test_threshold_count_must_match_window(self):
        def stale(source, rows, interval, limit, probe):
            reply = probe(source, limit)
            self.assertNotEqual(reply.source, source)
            self.assertEqual(reply.count, interval.rank)
            return "review"

        policy = Policies(check_latency_target=stale)
        self.assertIn("window-8", play(policy, "metrics-target-stale")[0])
        policy.check_latency_target = lambda s, b, i, t, p: "met" if p(s, t).count == 95 else "review"
        with self.assertRaisesRegex(ValueError, "下一窗口"):
            play(policy, "metrics-target-stale")

    def test_same_histogram_can_hide_different_percentiles(self):
        lines = play(Policies(), "metrics-rank-demo")
        for middle in (110, 490):
            values = [90] * 80 + [middle] * 16 + [900] * 3 + [2000]
            self.assertIn(f"{values[94]} ms", lines[1])
            self.assertEqual([sum(x <= bound for x in values) for bound in (100, 500, 1000)],
                             [80, 96, 99])

    def test_rank_flow_checks_exact_bucket_edge(self):
        bands = (LatencyBand(100_000, 80), LatencyBand(500_000, 16),
                 LatencyBand(1_000_000, 3), LatencyBand(None, 1))
        p95 = PercentileRange(95, 100_000, 500_000)
        p96 = PercentileRange(96, 100_000, 500_000)
        locate = Mock(side_effect=[p95, p96])
        policy = Policies(normalize_latency=Mock(return_value=bands), locate_percentile=locate)
        self.assertIn(read_latency().source, play(policy, "metrics-rank-flow")[0])
        policy.normalize_latency.assert_called_once_with(read_latency())
        self.assertEqual([c.args for c in locate.call_args_list], [(bands, 9500), (bands, 9600)])
        locate.side_effect = [p95, PercentileRange(96, 500_000, 1_000_000)]
        with self.assertRaisesRegex(ValueError, "目标名次"):
            play(policy, "metrics-rank-flow")

    def test_empty_band_still_bounds_tail(self):
        policy = Policies(locate_percentile=Mock(return_value=PercentileRange(99, 500_000, None)))
        self.assertIn("超过 500 ms", play(policy, "metrics-rank-tail")[0])
        policy.locate_percentile.return_value = PercentileRange(99, 100_000, None)
        with self.assertRaisesRegex(ValueError, "空桶"):
            play(policy, "metrics-rank-tail")

    def test_demo_exposes_raw_readings(self):
        lines = play(Policies(), "metrics-bucket-demo")
        self.assertIn("db-primary/window-7", lines[0])
        self.assertIn("500000 us", lines[4])
        self.assertIn("500 ms", lines[5])
        self.assertIn("96 次", lines[-1])

    def test_mixed_units_preserve_source_and_tail(self):
        bands = (LatencyBand(100_000, 80), LatencyBand(500_000, 16),
                 LatencyBand(1_000_000, 3), LatencyBand(None, 1))
        normalize = Mock(return_value=bands)
        policy = Policies(normalize_latency=normalize)
        lines = play(policy, "metrics-bucket-mixed")
        normalize.assert_called_once_with(read_latency())
        self.assertIn("16 次", lines[0])
        self.assertIn("具体耗时未知", lines[1])
        normalize.return_value = bands[:-1]
        with self.assertRaisesRegex(ValueError, "累计值"):
            play(policy, "metrics-bucket-mixed")

    def test_conflict_must_be_rejected(self):
        normalize = Mock(side_effect=ValueError("冲突"))
        policy = Policies(normalize_latency=normalize)
        self.assertIn("暂停引用", play(policy, "metrics-bucket-conflict")[0])
        sample = normalize.call_args.args[0]
        self.assertEqual([b.cumulative for b in sample.buckets[-2:]], [96, 97])
        normalize.side_effect = None
        with self.assertRaisesRegex(ValueError, "冲突"):
            play(policy, "metrics-bucket-conflict")
