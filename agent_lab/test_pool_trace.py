import unittest
from unittest.mock import Mock

from .pool_trace import (ActivitySlice, Checkout, HolderTime, PoolIncident, PoolSlice,
                         PoolTiming, WaitCitation, WaitCoverage, WaitEvidence, WaitInvestigation,
                         play, read_checkout)
from .runtime import Policies


class PoolTraceTests(unittest.TestCase):
    def test_cited_wait_verdict_survives_only_with_both_sources(self):
        cite = Mock(return_value=WaitCitation("below", ("A", "B"), 2, 4))
        assess = Mock(side_effect=[WaitCoverage("below", 10, 2, 4, ("C",)),
                                   WaitCoverage("unknown", 10, 1, 8, ("A", "C")),
                                   WaitCoverage("unknown", 10, 1, 6, ("B", "C"))])
        policy = Policies(cite_wait_verdict=cite, bound_wait_coverage=assess)
        self.assertIn("2 至 4", play(policy, "pool-cite-flow")[0])
        rows, reports, target = cite.call_args.args
        self.assertEqual(len(reports), 3)
        self.assertEqual(target, 5000)
        for attempt, names in zip(assess.call_args_list, (("B", "A"), ("B",), ("A",)), strict=True):
            self.assertEqual(attempt.args[0], rows)
            self.assertEqual(tuple(key for key, _ in attempt.args[1]), names)
            self.assertEqual(attempt.args[2], target)

    def test_reject_exact_count_using_uncited_request(self):
        cite = Mock(return_value=WaitCitation("below", ("A", "B"), 4, 4))
        with self.assertRaisesRegex(ValueError, "未知"):
            play(Policies(cite_wait_verdict=cite), "pool-cite-below")

    def test_probe_flow_preserves_timeout_uncertainty(self):
        def replay(rows, known, target, prices, budget, assess, fetch):
            self.assertEqual((prices, budget), ({"A": 3, "B": 1, "C": 1}, 5))
            self.assertEqual(assess(rows, known, target).missing, ("A", "B", "C"))
            with self.assertRaises(TimeoutError):
                fetch("B")
            reports = (("A", fetch("A")),)
            coverage = assess(rows, reports, target)
            return WaitInvestigation(coverage, 4, ("B", "A"), ("B",), reports)

        assess = Mock(side_effect=[WaitCoverage("unknown", 10, 0, 10, ("A", "B", "C")),
                                   WaitCoverage("met", 10, 5, 9, ("B", "C"))])
        policy = Policies(investigate_waits=replay, bound_wait_coverage=assess)
        lines = play(policy, "pool-probe-flow")
        self.assertIn("保留 1 点", lines[-1])
        self.assertEqual(assess.call_args.args[1], (("A", WaitEvidence(5, 1, 0, 0)),))
        self.assertEqual(play(policy, "pool-probe-timeout"), lines)

    def test_probe_scene_rejects_queries_after_decision(self):
        def overspend(rows, known, target, prices, budget, assess, fetch):
            with self.assertRaises(TimeoutError):
                fetch("B")
            fetch("A")
            fetch("C")

        with self.assertRaisesRegex(ValueError, "最后一点"):
            play(Policies(investigate_waits=overspend), "pool-probe-timeout")

    def test_partial_wait_reports_keep_the_same_denominator(self):
        assess = Mock(side_effect=[WaitCoverage("unknown", 10, 4, 8, ("B",)),
                                   WaitCoverage("met", 10, 5, 5)])
        verify = Mock(return_value=WaitEvidence(1, 1, 2, 0))
        policy = Policies(bound_wait_coverage=assess, verify_holder_waits=verify)
        self.assertIn("5/10", play(policy, "pool-coverage-flow")[-1])
        before, after = assess.call_args_list
        self.assertEqual(before.args[0], after.args[0])
        self.assertEqual(sum(row.outside_query_ms for row in before.args[0]), 10)
        self.assertEqual(before.args[1][0], before.args[1][1])
        self.assertEqual(after.args[1], (*before.args[1], ("B", verify.return_value)))
        self.assertEqual(verify.call_args.args[0], "B")
        self.assertEqual(after.args[2], 5000)

    def test_observed_subset_cannot_stand_for_the_whole_pool(self):
        assess = Mock(return_value=WaitCoverage("met", 6, 4, 4))
        with self.assertRaisesRegex(ValueError, "分母"):
            play(Policies(bound_wait_coverage=assess), "pool-coverage-partial")

    def test_wait_flow_uses_activity_and_scopes_waits(self):
        parts = (ActivitySlice(0, 1, ()), ActivitySlice(1, 3, ("x",)), ActivitySlice(3, 6, ("x", "y")),
                 ActivitySlice(6, 8, ("x",)), ActivitySlice(8, 10, ()))
        annotate = Mock(return_value=parts)
        verify = Mock(return_value=WaitEvidence(3, 4, 3, 0))
        policy = Policies(trace_holder_activity=annotate, verify_holder_waits=verify)
        self.assertIn("3 ms 有同步等待证据", play(policy, "pool-wait-flow")[0])
        request, actual, waits = verify.call_args.args
        self.assertEqual(request, annotate.call_args.args[0].request_id)
        self.assertEqual(actual, parts)
        self.assertEqual(waits[0], waits[2])
        self.assertNotEqual(waits[1].request_id, request)

    def test_only_disputed_time_is_flagged(self):
        clean = WaitEvidence(3, 4, 3, 0)
        verify = Mock(side_effect=[clean, WaitEvidence(3, 3, 3, 1)])
        policy = Policies(verify_holder_waits=verify)
        self.assertIn("[4, 5)", play(policy, "pool-wait-conflict")[-1])
        first, second = verify.call_args_list
        self.assertEqual(first.args[2], second.args[2][:-1])
        self.assertEqual(second.args[2][-1].span_id, "y")
        verify.side_effect = [clean, WaitEvidence(4, 3, 3, 0)]
        with self.assertRaisesRegex(ValueError, "两个等待目标"):
            play(policy, "pool-wait-conflict")

    def test_parallel_activity_is_counted_once(self):
        parts = (ActivitySlice(1, 2, ()), ActivitySlice(2, 3, ("x",)), ActivitySlice(3, 4, ("x", "y")),
                 ActivitySlice(6, 7, ("x", "y")), ActivitySlice(7, 8, ("x",)), ActivitySlice(8, 10, ()))
        annotate = Mock(return_value=parts)
        rank = Mock(return_value=(HolderTime("A", 9, 2, 7),))
        policy = Policies(trace_holder_activity=annotate, rank_pool_holders=rank)
        lines = play(policy, "pool-activity-flow")
        self.assertIn("有 4 ms", lines[0])
        self.assertIn("3 ms 缺少记录", lines[1])
        trace, slices, capacity, event, calls = annotate.call_args.args
        self.assertEqual(rank.call_args.args[0][0], trace)
        self.assertEqual(rank.call_args.args[1:], (slices, capacity, event))
        self.assertEqual(calls[1].span_id, calls[2].span_id)
        self.assertNotEqual(calls[1].request_id, calls[2].request_id)

    def test_unobserved_time_cannot_be_discarded(self):
        annotate = Mock(return_value=(ActivitySlice(2, 4, ("x",)), ActivitySlice(6, 8, ("x",))))
        with self.assertRaisesRegex(ValueError, "无记录"):
            play(Policies(trace_holder_activity=annotate), "pool-activity-overlap")

    def test_holder_flow_excludes_recovery_gap(self):
        holders = (HolderTime("A", 7, 4, 3), HolderTime("C", 3, 0, 3), HolderTime("B", 4, 4, 0))
        rank = Mock(return_value=holders)
        policy = Policies(rank_pool_holders=rank)
        lines = play(policy, "pool-holder-gap")
        rows, slices, capacity, event = rank.call_args.args
        self.assertEqual(rows[1], rows[-1])
        self.assertEqual(rows[1].calls[0], rows[1].calls[1])
        self.assertEqual(rows[1].calls[0].call_id, rows[2].calls[0].call_id)
        self.assertEqual(sum(h.held_ms for h in holders), capacity * event.busy_ms)
        self.assertIn("14 连接", lines[0])
        policy.pool_timeline = Mock(return_value=slices)
        policy.pool_incidents = Mock(return_value=(event,))
        self.assertEqual(play(policy, "pool-holder-flow"), lines)
        policy.pool_timeline.assert_called_once_with(rows, 2, 0, 12)
        policy.pool_incidents.assert_called_once_with(slices, 2, 5, 1)

    def test_holder_ranking_rejects_counting_the_whole_event(self):
        policy = Policies(rank_pool_holders=Mock(return_value=(HolderTime("A", 8, 5, 3),)))
        with self.assertRaisesRegex(ValueError, "宽限间隔"):
            play(policy, "pool-holder-gap")

    def test_alert_reuses_timeline_for_grace_comparison(self):
        slices = (PoolSlice(0, 1, 1, 0), PoolSlice(1, 4, 1, 1), PoolSlice(4, 5, 1, 0),
                  PoolSlice(5, 6, 1, 1), PoolSlice(6, 8, 1, 2), PoolSlice(8, 9, 1, 1),
                  PoolSlice(9, 12, 1, 0))
        timeline = Mock(return_value=slices)
        detect = Mock(side_effect=[(), (PoolIncident(1, 9, 7, 7, 2, 9),)])
        policy = Policies(pool_timeline=timeline, pool_incidents=detect)
        lines = play(policy, "pool-alert-flow")
        self.assertIn("第 7 ms", lines[0])
        self.assertIn("9 人·毫秒", lines[1])
        rows, capacity, start, end = timeline.call_args.args
        self.assertEqual((capacity, start, end), (1, 0, 12))
        self.assertEqual([(r.requested, r.finished) for r in rows if r.acquired is None],
                         [(1, 4), (5, 9), (6, 8)])
        self.assertEqual([c.args for c in detect.call_args_list], [(slices, 1, 5, 0), (slices, 1, 5, 1)])

    def test_alert_rejects_early_trigger_and_ignored_gap(self):
        wrong = (PoolIncident(1, 9, 6, 7, 2, 9),)
        for answers, message in (([wrong], "不足"), ([(), wrong], "提前")):
            policy = Policies(pool_incidents=Mock(side_effect=answers))
            with self.assertRaisesRegex(ValueError, message):
                play(policy, "pool-alert-gap")

    def test_waiting_area_and_congestion_are_distinct(self):
        slices = (PoolSlice(0, 4, 2, 0), PoolSlice(4, 6, 2, 1), PoolSlice(6, 8, 2, 2),
                  PoolSlice(8, 9, 2, 1), PoolSlice(9, 10, 2, 0), PoolSlice(10, 11, 1, 0),
                  PoolSlice(11, 12, 1, 1), PoolSlice(12, 13, 0, 1), PoolSlice(13, 14, 0, 0))
        timeline = Mock(return_value=slices)
        timings = [PoolTiming(0, 8, 0, 8), PoolTiming(0, 10, 0, 10), PoolTiming(4, 4, 0, 4),
                   PoolTiming(3, 0, 0, 0), PoolTiming(2, 0, 0, 0)]
        measure = Mock(side_effect=timings)
        policy = Policies(measure_checkout=measure, pool_timeline=timeline)
        lines = play(policy, "pool-load-flow")
        self.assertIn("5 ms", lines[0])
        self.assertIn("9 ms", lines[1])
        traces = tuple(c.args[0] for c in measure.call_args_list)
        timeline.assert_called_once_with(traces, 2, 0, 14)
        self.assertEqual(traces[0].finished, traces[2].acquired)
        self.assertEqual(play(policy, "pool-load-overlap"), lines[:1])

    def test_pressure_replay_rejects_missing_idle_periods(self):
        timeline = Mock(return_value=(PoolSlice(4, 9, 2, 1),))
        with self.assertRaisesRegex(ValueError, "交接"):
            play(Policies(pool_timeline=timeline), "pool-load-overlap")

    def test_demo_preserves_duplicate_observations(self):
        lines = play(Policies(), "pool-time-demo")
        self.assertEqual(lines[1], lines[3])
        self.assertIn("q1", lines[2])
        self.assertIn("SQL", lines[-1])

    def test_replay_distinguishes_timeout_from_holding(self):
        measure = Mock(side_effect=[PoolTiming(800, 200, 50, 150), PoolTiming(500, 0, 0, 0)])
        policy = Policies(measure_checkout=measure)
        lines = play(policy, "pool-time-replay")
        self.assertIn("查询调用占 50 ms", lines[0])
        self.assertIn("未拿到连接", lines[1])
        self.assertEqual([c.args[0] for c in measure.call_args_list],
                         [read_checkout(), Checkout("req-8", 30, None, 530)])
        measure.side_effect = [PoolTiming(800, 200, 80, 120)]
        with self.assertRaisesRegex(ValueError, "重复上报"):
            play(policy, "pool-time-replay")

    def test_overlap_must_be_flagged(self):
        measure = Mock(side_effect=ValueError("重叠"))
        policy = Policies(measure_checkout=measure)
        self.assertIn("暂停", play(policy, "pool-time-invalid")[0])
        _, first, _, extra = measure.call_args.args[0].calls
        self.assertNotEqual(first.call_id, extra.call_id)
        self.assertLess(first.start, extra.start)
        self.assertLess(extra.start, first.end)
        measure.side_effect = None
        with self.assertRaisesRegex(ValueError, "重叠区间"):
            play(policy, "pool-time-invalid")
