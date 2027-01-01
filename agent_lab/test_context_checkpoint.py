import json
import sqlite3
import unittest
import zlib
from contextlib import closing, contextmanager
from fractions import Fraction
from unittest.mock import Mock

from .context_checkpoint import (
    IncompleteAudit, ReceiptArchive, ReceiptRing, ReceiptSignal, audit_line, checkpoint_edges, play,
)
from .runtime import Policies


class CheckpointTests(unittest.TestCase):
    def test_claimfinal_flow_binds_citations_to_verified_states(self):
        merge = Mock(return_value=((5, "passed"), (7, "passed")))
        replay = Mock(return_value=((1, 3),))
        check = Mock(return_value=("current", 1))
        decide = Mock(return_value=("supported", (5, 7)))
        policy = Policies(merge_claim_states=merge, replay_claim_history=replay,
                          check_claim_freshness=check, decide_diagnosis=decide)
        report = play(policy, "checkpoint-claimfinal-flow")[0]
        for phrase in ("［5］", "［7］", "尚不能排除", "未执行重启"):
            self.assertIn(phrase, report)
        self.assertEqual(tuple(replay.call_args.args[1]), merge.return_value)
        self.assertEqual(tuple(check.call_args.args[1]), replay.return_value)
        freshness, states, facts, visible = decide.call_args.args
        self.assertEqual(freshness, check.return_value)
        self.assertEqual(tuple(states), merge.return_value)
        self.assertEqual(tuple(facts), ((5, "log", "support"), (7, "metrics", "support")))
        self.assertEqual(visible, {5, 7})
        check.return_value = ("stale", None)
        with self.assertRaisesRegex(ValueError, "连续覆盖"):
            play(policy, "checkpoint-claimfinal-flow")
        decide.assert_called_once()

    def test_claimfinal_blocks_disclosure_of_restricted_counterevidence(self):
        decide = Mock(return_value=("supported", (5, 7)))
        policy = Policies(decide_diagnosis=decide)
        with self.assertRaisesRegex(ValueError, "暂缓"):
            play(policy, "checkpoint-claimfinal-restricted")
        decide.return_value = ("restricted", ())
        self.assertEqual(play(policy, "checkpoint-claimfinal-restricted"),
                         ("证据披露受限，暂缓诊断，不列引用，不执行重启。",))

    def test_claimfresh_flow_uses_latest_matching_interval(self):
        replay = Mock(return_value=((0, 1), (3, 5)))
        check = Mock(return_value=("current", 3))
        policy = Policies(replay_claim_history=replay, check_claim_freshness=check)
        self.assertIn("恰好", play(policy, "checkpoint-claimfresh-flow")[0])
        last, matches, ttl, samples, minimum = check.call_args.args
        self.assertEqual(tuple(matches), replay.return_value)
        self.assertEqual((last, ttl, minimum), (5, {"log": 6, "probe": 2}, 3))
        self.assertEqual(tuple(samples), ((0, "log"), (0, "probe"), (2, "probe"), (4, "probe")))

    def test_claimfresh_gap_resets_coverage(self):
        check = Mock(return_value=("current", 0))
        policy = Policies(check_claim_freshness=check)
        with self.assertRaisesRegex(ValueError, "重新计数"):
            play(policy, "checkpoint-claimfresh-gap")
        check.return_value = ("warming", 4)
        self.assertIn("尚未达到", play(policy, "checkpoint-claimfresh-gap")[0])

    def test_claimproof_flow_preserves_empty_batch_and_gaps(self):
        merge = Mock(return_value=((5, "passed"), (7, "passed")))
        replay = Mock(return_value=((2, 3), (5, 5)))
        policy = Policies(merge_claim_states=merge, replay_claim_history=replay)
        self.assertIn("撤销", play(policy, "checkpoint-claimproof-flow")[0])
        start, report, batches = replay.call_args.args
        self.assertEqual(start, {5: "failed", 7: "passed"})
        self.assertEqual(tuple(report), merge.return_value)
        self.assertEqual([len(tuple(batch)) for batch in batches], [2, 1, 0, 1, 1])
        replay.return_value = ((2, 5),)
        with self.assertRaisesRegex(ValueError, "断开区间"):
            play(policy, "checkpoint-claimproof-flow")

    def test_claimproof_rejects_transient_match(self):
        replay = Mock(return_value=((1, 1),))
        policy = Policies(replay_claim_history=replay)
        with self.assertRaisesRegex(ValueError, "批内"):
            play(policy, "checkpoint-claimproof-atomic")
        replay.return_value = ()
        self.assertIn("不能作为", play(policy, "checkpoint-claimproof-atomic")[0])

    def test_claimmerge_flow_keeps_page_order_separate_from_targets(self):
        fetch = Mock(return_value=((0, "passed"), (2, "passed"), (1, "ready")))
        merge = Mock(return_value=((5, "passed"), (9, "ready")))
        policy = Policies(read_claim_pages=fetch, merge_claim_states=merge)
        self.assertIn("两条结论", play(policy, "checkpoint-claimmerge-flow")[0])
        report, deps, targets, updates = merge.call_args.args
        self.assertEqual(tuple(report), ((5, "failed"), (9, "skipped"), (5, "failed")))
        self.assertEqual(deps, {9: (5,), 5: ()})
        self.assertEqual(targets, (0, 1, 2))
        self.assertEqual(tuple(updates), fetch.return_value)

    def test_claimmerge_rejects_silent_promotion(self):
        merge = Mock(return_value=((5, "passed"), (9, "passed")))
        policy = Policies(merge_claim_states=merge)
        with self.assertRaisesRegex(ValueError, "不能推定"):
            play(policy, "checkpoint-claimmerge-stale")
        merge.side_effect = ValueError("stale")
        self.assertIn("等待核对", play(policy, "checkpoint-claimmerge-stale")[0])

    def test_claimread_flow_passes_full_manifest(self):
        def fetch(requests, versions, manifest, read):
            self.assertEqual(tuple(requests), screen.return_value)
            self.assertEqual(manifest["log", 4], {0, 1})
            for page in (4, 7):
                header = read("log", page, versions["log"])
                self.assertEqual(header[:3], ("log", page, 7))
            return ((0, "passed"), (2, "failed"))

        screen = Mock(return_value=(("log", 4, (0,)), ("log", 7, (2,))))
        policy = Policies(screen_claim_pages=screen, read_claim_pages=fetch)
        self.assertIn("不输出", play(policy, "checkpoint-claimread-flow")[0])

    def test_claimread_drift_requires_rejection_after_second_read(self):
        def fetch(requests, versions, manifest, read):
            self.assertEqual([read(s, p, versions[s])[2] for s, p, _ in requests], [7, 8])
            raise ValueError("version")

        policy = Policies(read_claim_pages=fetch)
        self.assertIn("整批拒绝", play(policy, "checkpoint-claimread-drift")[0])
        with self.assertRaisesRegex(ValueError, "混合版本"):
            play(Policies(read_claim_pages=Mock(return_value=())), "checkpoint-claimread-drift")

    def test_claimgate_flow_preserves_physical_pages(self):
        plan = Mock(return_value=(3, 1, (0, 2)))
        screen = Mock(return_value=(("log", 4, (0,)), ("log", 7, (2,))))
        policy = Policies(plan_claim_recheck=plan, screen_claim_pages=screen)
        self.assertIn("预算 3", play(policy, "checkpoint-claimgate-flow")[0])
        last, rows, proposal, costs, budget, allowed = screen.call_args.args
        self.assertEqual((last, proposal, budget, allowed), (2, plan.return_value, 3, {0, 2, 3}))
        self.assertEqual(costs, {"log": 3, "probe": 5})
        self.assertEqual(tuple((s, w) for s, _, w in rows), tuple(plan.call_args.args[1]))

    def test_claimgate_rejects_unauthorized_neighbor(self):
        screen = Mock(return_value=(("log", 1, (0,)),))
        policy = Policies(screen_claim_pages=screen)
        with self.assertRaisesRegex(ValueError, "未授权行"):
            play(policy, "checkpoint-claimgate-neighbor")
        screen.side_effect = ValueError("denied")
        self.assertIn("读取前", play(policy, "checkpoint-claimgate-neighbor")[0])

    def test_claimrepair_flow_uses_all_rows_after_clash(self):
        locate = Mock(return_value=(0,))
        plan = Mock(return_value=(3, 4, (0, 3)))
        policy = Policies(locate_claim_clash=locate, plan_claim_recheck=plan)
        self.assertIn("共用一次", play(policy, "checkpoint-claimrepair-flow")[0])
        last, rows, costs = plan.call_args.args
        self.assertEqual((last, costs), (6, {"log": 3, "probe": 5}))
        windows = tuple(window for _, window in rows)
        self.assertEqual(windows, (None, (2, 4), (4, 6), (0, 1)))
        self.assertEqual(tuple(locate.call_args.args[0]), windows)

    def test_claimrepair_rejects_per_row_charging(self):
        plan = Mock(return_value=(5, 0, (2,)))
        policy = Policies(plan_claim_recheck=plan)
        with self.assertRaisesRegex(ValueError, "一次费用"):
            play(policy, "checkpoint-claimrepair-shared")
        plan.return_value = (3, 1, (0, 1))
        self.assertIn("合计费用 3", play(policy, "checkpoint-claimrepair-shared")[0])

    def test_claimclash_flow_preserves_impossible_single_row(self):
        find = Mock(side_effect=[(0, 0), (1, 1), None])
        locate = Mock(return_value=(2,))
        policy = Policies(find_claim_window=find, locate_claim_clash=locate)
        self.assertIn("仅此一行", play(policy, "checkpoint-claimclash-flow")[0])
        self.assertEqual(tuple(locate.call_args.args[0]), ((0, 0), (1, 1), None))
        self.assertEqual([tuple(call.args[1]) for call in find.call_args_list],
                         [((5, "failed"),), ((9, "ready"),), ((9, "failed"),)])

    def test_claimclash_prefers_lexicographic_pair(self):
        locate = Mock(return_value=(1, 2))
        policy = Policies(locate_claim_clash=locate)
        with self.assertRaisesRegex(ValueError, "先发现"):
            play(policy, "checkpoint-claimclash-order")
        locate.return_value = (0, 3)
        self.assertIn("端点相交", play(policy, "checkpoint-claimclash-order")[0])

    def test_claimwindow_flow_replays_history_for_each_lookup(self):
        def find(last, report, lookup):
            self.assertEqual(last, 3)
            self.assertEqual(tuple(report), ((5, "passed"), (9, "ready")))
            self.assertEqual((lookup(2, 9), lookup(0, 5)), ("ready", "failed"))
            return (1, 2)

        query = Mock(side_effect=[("ready",), ("failed",)])
        policy = Policies(find_claim_window=find, query_claim_state=query)
        self.assertIn("无法确定", play(policy, "checkpoint-claimwindow-flow")[0])
        for call, point in zip(query.call_args_list, ((2, 9), (0, 5)), strict=True):
            self.assertEqual(tuple(call.args[1]), (5, 5, 9))
            self.assertEqual(tuple(call.args[3]), (point,))

    def test_claimwindow_rejects_mixed_snapshot(self):
        find = Mock(return_value=(0, 1))
        policy = Policies(find_claim_window=find)
        with self.assertRaisesRegex(ValueError, "没有交集"):
            play(policy, "checkpoint-claimwindow-mixed")
        find.return_value = None
        self.assertIn("混用", play(policy, "checkpoint-claimwindow-mixed")[0])

    def test_claimstate_flow_preserves_event_positions(self):
        resume = Mock(return_value=((9,), (), (2,)))
        query = Mock(return_value=("passed", "ready", "skipped", "ready"))
        policy = Policies(resume_claim_reviews=resume, query_claim_state=query)
        self.assertIn("时点 2", play(policy, "checkpoint-claimstate-flow")[0])
        states, events, released, queries = query.call_args.args
        self.assertEqual(tuple(states), tuple(resume.call_args.args[1]))
        self.assertEqual(tuple(events), (5, 5, 9))
        self.assertEqual(tuple(released), resume.return_value)
        self.assertEqual(tuple(queries), ((3, 9), (2, 9), (0, 9), (3, 2)))

    def test_claimstate_rejects_truncated_history(self):
        query = Mock(return_value=("ready",))
        policy = Policies(query_claim_state=query)
        with self.assertRaisesRegex(ValueError, "静默截断"):
            play(policy, "checkpoint-claimstate-skew")
        query.side_effect = ValueError("incomplete")
        self.assertIn("末条回执", play(policy, "checkpoint-claimstate-skew")[0])

    def test_claimresume_flow_uses_full_dependencies(self):
        explain = Mock(return_value=((2, (5, 7)),))
        resume = Mock(return_value=((), (), (2,)))
        policy = Policies(explain_skipped_claims=explain, resume_claim_reviews=resume)
        self.assertIn("第三份", play(policy, "checkpoint-claimresume-flow")[0])
        rows, states, events = resume.call_args.args
        self.assertEqual(tuple(rows), tuple(explain.call_args.args[0]))
        self.assertEqual(tuple(states), tuple(explain.call_args.args[1]))
        self.assertEqual(tuple(events), (5, 7, 11))
        resume.return_value = ((), (2,), ())
        with self.assertRaisesRegex(ValueError, "仍须等待"):
            play(policy, "checkpoint-claimresume-flow")

    def test_claimresume_rejects_counting_duplicate_confirmation(self):
        resume = Mock(return_value=((8, 9), (), (2,), ()))
        policy = Policies(resume_claim_reviews=resume)
        with self.assertRaisesRegex(ValueError, "重复"):
            play(policy, "checkpoint-claimresume-replay")
        resume.return_value = ((8, 9), (), (), (2,))
        self.assertIn("直到 9", play(policy, "checkpoint-claimresume-replay")[0])

    def test_claimwhy_flow_traces_shared_failure(self):
        run = Mock(return_value=((5, "failed"), (8, "skipped"), (9, "skipped"), (2, "skipped")))
        explain = Mock(return_value=((8, (5,)), (9, (5,)), (2, (5,))))
        policy = Policies(run_claim_waves=run, explain_skipped_claims=explain)
        self.assertIn("唯一", play(policy, "checkpoint-claimwhy-flow")[0])
        rows, results = explain.call_args.args
        self.assertEqual(tuple(rows), tuple(run.call_args.args[0]))
        self.assertEqual(tuple(results), run.return_value)
        self.assertEqual(tuple(run.call_args.args[2]((5,))), ((5, False),))

    def test_claimwhy_rejects_truncation_before_deduplication(self):
        explain = Mock(return_value=((8, (5, 11)), (9, (5, 7)), (2, (5,))))
        policy = Policies(explain_skipped_claims=explain)
        with self.assertRaisesRegex(ValueError, "去重"):
            play(policy, "checkpoint-claimwhy-merge")
        explain.return_value = ((8, (5, 11)), (9, (5, 7)), (2, (5, 7)))
        self.assertIn("至少两个", play(policy, "checkpoint-claimwhy-merge")[0])

    def test_claimrun_flow_checks_actual_dispatch(self):
        def run(rows, waves, review):
            self.assertEqual(tuple(rows), ((2, (1,)), (5, ()), (7, ()), (9, (2,))))
            self.assertEqual(tuple(review(waves[0])), ((7, True), (5, False)))
            self.assertEqual(tuple(review((9,))), ((9, True),))
            return ((5, "failed"), (7, "passed"), (2, "skipped"), (9, "passed"))

        plan = Mock(return_value=((5, 7), (2, 9)))
        policy = Policies(plan_claim_waves=plan, run_claim_waves=run)
        self.assertIn("只送审观察 9", play(policy, "checkpoint-claimrun-flow")[0])

    def test_claimrun_duplicate_requires_stop_before_next_batch(self):
        def run(rows, waves, review):
            self.assertEqual(tuple(review(waves[0])), ((7, True), (7, True)))
            if late:
                review(waves[1])
            raise ValueError("duplicate")

        policy = Policies(run_claim_waves=run)
        late = False
        self.assertIn("结果缺失", play(policy, "checkpoint-claimrun-duplicate")[0])
        late = True
        with self.assertRaisesRegex(ValueError, "首批报错"):
            play(policy, "checkpoint-claimrun-duplicate")

    def test_claimwaves_flow_schedules_new_report(self):
        diff = Mock(return_value=((5,), (4,), (2,), (8, 9)))
        plan = Mock(return_value=((5,), (2,), (8, 9)))
        policy = Policies(diff_claim_reports=diff, plan_claim_waves=plan)
        self.assertIn("第三批", play(policy, "checkpoint-claimwaves-flow")[0])
        rows, changes, slots = plan.call_args.args
        self.assertEqual(tuple(rows), tuple(diff.call_args.args[1]))
        self.assertEqual((changes, slots), (diff.return_value, 2))
        plan.return_value = ((5, 2), (8, 9))
        with self.assertRaisesRegex(ValueError, "依次确认"):
            play(policy, "checkpoint-claimwaves-flow")

    def test_claimwaves_reprioritizes_after_barrier(self):
        plan = Mock(return_value=((5, 7), (9, 11), (2,)))
        policy = Policies(plan_claim_waves=plan)
        with self.assertRaisesRegex(ValueError, "重新排序"):
            play(policy, "checkpoint-claimwaves-barrier")
        plan.return_value = ((5, 7), (2, 9), (11,))
        self.assertIn("单独复核", play(policy, "checkpoint-claimwaves-barrier")[0])

    def test_claimdiff_flow_compares_only_retained_rows(self):
        old = ((0, ()), (1, (2,)), (2, ()))
        new = ((1, (1,)), (2, ()))
        scope = Mock(side_effect=[(old, ()), (new, ((0, 0),))])
        diff = Mock(return_value=((), (0,), (), ()))
        policy = Policies(scope_claim_report=scope, diff_claim_reports=diff)
        self.assertIn("同一份日志", play(policy, "checkpoint-claimdiff-flow")[0])
        self.assertEqual([call.args[3] for call in scope.call_args_list], [0, 1])
        self.assertEqual(tuple(map(tuple, diff.call_args.args)), (old, new))

    def test_claimdiff_rejects_missed_indirect_change(self):
        diff = Mock(return_value=((5,), (4,), (2,), (8,)))
        policy = Policies(diff_claim_reports=diff)
        with self.assertRaisesRegex(ValueError, "两条路径"):
            play(policy, "checkpoint-claimdiff-replace")
        diff.return_value = ((5,), (4,), (2,), (8, 9))
        self.assertIn("间接复核", play(policy, "checkpoint-claimdiff-replace")[0])

    def test_claimscope_flow_passes_risk_and_requested_ids(self):
        probe = (("n",), 1)
        propagate = Mock(return_value=(probe, probe, None, None))
        scope = Mock(return_value=(((2, (1,)), (3, ())), ((0, 1),)))
        policy = Policies(propagate_claim_cuts=propagate, scope_claim_report=scope)
        self.assertIn("时间依据", play(policy, "checkpoint-claimscope-flow")[0])
        deps, risks, targets, budget = scope.call_args.args
        self.assertEqual(deps, ((1, 2), (), (3,), ()))
        self.assertEqual(tuple(risks), propagate.return_value)
        self.assertEqual((tuple(targets), budget), ((0, 2), 1))

    def test_claimscope_rejects_sorted_references(self):
        scope = Mock(return_value=(((1, (1, 2)), (3, ()), (4, ())), ((2, 2),)))
        policy = Policies(scope_claim_report=scope)
        with self.assertRaisesRegex(ValueError, "引用顺序"):
            play(policy, "checkpoint-claimscope-remap")
        scope.return_value = (((1, (2, 1)), (3, ()), (4, ())), ((2, 2),))
        self.assertIn("旧行 2", play(policy, "checkpoint-claimscope-remap")[0])

    def test_claimdeps_flow_passes_probe_cut_to_report(self):
        cut = Mock(return_value=("n",))
        probe = (("n",), 1)
        propagate = Mock(return_value=(probe, probe, (("d", "e"), 2), None))
        policy = Policies(minimum_ticket_cut=cut, propagate_claim_cuts=propagate)
        self.assertIn("独立", play(policy, "checkpoint-claimdeps-flow")[0])
        claims = tuple(propagate.call_args.args[0])
        self.assertEqual(claims, ((None, (1, 2)), (("n",), ()), (("d", "e"), ()), (None, ())))
        propagate.return_value = (None, probe, (("d", "e"), 2), None)
        with self.assertRaisesRegex(ValueError, "探测结论"):
            play(policy, "checkpoint-claimdeps-flow")

    def test_claimdeps_cycle_requires_rejection(self):
        propagate = Mock(return_value=(None, None))
        policy = Policies(propagate_claim_cuts=propagate)
        with self.assertRaisesRegex(ValueError, "互相引用"):
            play(policy, "checkpoint-claimdeps-cycle")
        propagate.side_effect = ValueError("cycle")
        self.assertIn("循环论证", play(policy, "checkpoint-claimdeps-cycle")[0])

    def test_faultset_flow_uses_same_evidence(self):
        guarantee = Mock(return_value=(("guaranteed", None),))
        cut = Mock(return_value=("a", "b"))
        policy = Policies(guarantee_citation_claims=guarantee, minimum_ticket_cut=cut)
        self.assertIn("只剩 c", play(policy, "checkpoint-faultset-flow")[0])
        pages, selected, claims = guarantee.call_args.args
        pending, chosen, options = cut.call_args.args
        self.assertEqual(tuple(pages), tuple(pending))
        self.assertEqual(selected, chosen)
        self.assertEqual(tuple(claims), (tuple(options),))
        cut.return_value = ("b", "c")
        with self.assertRaisesRegex(ValueError, "字典序"):
            play(policy, "checkpoint-faultset-flow")

    def test_faultset_rejects_redundant_ticket(self):
        cut = Mock(return_value=("a", "b", "c"))
        policy = Policies(minimum_ticket_cut=cut)
        with self.assertRaisesRegex(ValueError, "唯一的依赖"):
            play(policy, "checkpoint-faultset-greedy")
        cut.return_value = ("b", "c")
        self.assertIn("六组", play(policy, "checkpoint-faultset-greedy")[0])

    def test_guarantee_flow_preserves_unselected_claims(self):
        hedge = Mock(return_value=(4, 8, (1, 8), "a"))
        guarantee = Mock(return_value=(("conditional", "a"), ("blocked", None), ("conditional", "b")))
        policy = Policies(hedge_citation_pages=hedge, guarantee_citation_claims=guarantee)
        self.assertIn("没有固定", play(policy, "checkpoint-guarantee-flow")[0])
        pages, selected, claims = guarantee.call_args.args
        self.assertEqual(tuple(pages), tuple(hedge.call_args.args[0]))
        self.assertEqual(selected, (1, 8))
        self.assertEqual(tuple(claims), (((0,),), ((1,),), ((2,),)))

    def test_guarantee_rejects_shared_ticket_as_independent_backup(self):
        guarantee = Mock(return_value=(("guaranteed", None), ("guaranteed", None)))
        with self.assertRaisesRegex(ValueError, "依赖 b"):
            play(Policies(guarantee_citation_claims=guarantee), "checkpoint-guarantee-alternatives")

    def test_resilient_flow_compares_plans_under_same_budget(self):
        plan = Mock(return_value=(23, (1, 4), (0, 1, 3, 4)))
        hedge = Mock(return_value=(6, 12, (1, 8), "a"))
        policy = Policies(prioritize_citation_pages=plan, hedge_citation_pages=hedge)
        self.assertIn("保底 6 分", play(policy, "checkpoint-resilient-flow")[0])
        pages, claims, budget = plan.call_args.args
        other, items, limit = hedge.call_args.args
        self.assertEqual(tuple(pages), tuple(other))
        self.assertEqual(tuple(claims), tuple(items))
        self.assertEqual((budget, limit), (2, 2))

    def test_resilient_rejects_independent_page_failure_assumption(self):
        hedge = Mock(return_value=(4, 8, (1, 4), "a"))
        with self.assertRaisesRegex(ValueError, "一起失败"):
            play(Policies(hedge_citation_pages=hedge), "checkpoint-resilient-shared")

    def test_unlock_flow_shares_missing_pages_between_claims(self):
        pending = (("a", 1, (0, 3)), ("a", 4, (1,)), ("b", 8, (2,)))
        trace = Mock(return_value=(((4, 0, 0, "p0"),), pending))
        plan = Mock(return_value=(15, (4, 8), (1, 2, 3)))
        policy = Policies(trace_citation_gaps=trace, prioritize_citation_pages=plan)
        self.assertIn("总权重 15", play(policy, "checkpoint-unlock-flow")[0])
        pages, claims, budget = plan.call_args.args
        self.assertEqual((tuple(pages), budget), (pending, 2))
        self.assertEqual(tuple(claims), ((6, (0, 3)), (10, (1, 2)), (2, (4,)), (3, (1, 2, 4))))

    def test_unlock_rejects_greedy_single_page_gain(self):
        plan = Mock(return_value=(6, (1,), (0,)))
        with self.assertRaisesRegex(ValueError, "两页组合"):
            play(Policies(prioritize_citation_pages=plan), "checkpoint-unlock-pair")

    def test_impact_flow_passes_full_gap_to_citation_filter(self):
        collect = Mock(return_value=(((0, "p0"), (4, "p4")), (("t", 1, 3),)))
        trace = Mock(return_value=(((0, 4, 0, "p4"), (2, 0, 0, "p0")), (("t", 2, (1, 3)),)))
        policy = Policies(collect_citation_pages=collect, trace_citation_gaps=trace)
        self.assertIn("只有第 2 页", play(policy, "checkpoint-impact-flow")[0])
        rows, size, pages, gaps = trace.call_args.args
        self.assertEqual((tuple(pages), tuple(gaps)), collect.return_value)
        self.assertEqual((tuple(rows), size), (((0, 8), (1, 5), (2, 0), (3, 4)), 2))

    def test_impact_rejects_duplicate_fetch_for_shared_page(self):
        ready = ((0, 4, 0, "p"), (2, 0, 0, "p"))
        trace = Mock(return_value=(ready, (("t", 2, (1,)), ("t", 2, (3,)))))
        with self.assertRaisesRegex(ValueError, "合并补读"):
            play(Policies(trace_citation_gaps=trace), "checkpoint-impact-shared")

    def test_pagegap_flow_binds_receipts_to_dispatched_tickets(self):
        dispatch = Mock(return_value=("t0", "t2"))
        collect = Mock(return_value=(((0, "p0"), (2, "p2"), (4, "p4")), (("t2", 3, 3),)))
        policy = Policies(dispatch_citation_pages=dispatch, collect_citation_pages=collect)
        self.assertIn("仍缺第 3 页", play(policy, "checkpoint-pagegap-flow")[0])
        spans, tickets, snapshot, events = collect.call_args.args
        self.assertEqual(spans, dispatch.call_args.args[6][1])
        self.assertEqual((tickets, snapshot), (dispatch.return_value, "s"))
        self.assertEqual([event[2] for event in events], [4, 0, 2, 4])

    def test_pagegap_rejects_early_return_after_last_page(self):
        collect = Mock(return_value=(((0, "p0"),), ()))
        with self.assertRaisesRegex(ValueError, "快照"):
            play(Policies(collect_citation_pages=collect), "checkpoint-pagegap-stale")

    def test_preflight_catches_early_read_before_late_denial(self):
        def dispatch(*args):
            args[-1](0, 0)
            raise ValueError("第二批被拒绝")

        with self.assertRaisesRegex(ValueError, "第一批"):
            play(Policies(dispatch_citation_pages=dispatch), "checkpoint-preflight-denied")

    def test_preflight_flow_checks_current_permissions_before_fetch(self):
        planner = Mock(return_value=(4, ((0, 0), (2, 4))))

        def dispatch(rows, size, width, limit, budget, blocked, plan, fetch):
            self.assertEqual(tuple(rows), tuple(planner.call_args.args[0]))
            self.assertEqual((size, width, limit, budget, tuple(blocked)), (2, 3, 2, 4, (1,)))
            self.assertEqual(plan, planner.return_value)
            return tuple(fetch(*span) for span in plan[1])

        policy = Policies(plan_citation_pages=planner, dispatch_citation_pages=dispatch)
        self.assertIn("两张票", play(policy, "checkpoint-preflight-flow")[0])

    def test_pages_flow_uses_reordered_rows(self):
        rebind = Mock(return_value=((0, 6), (1, 0), (2, 4)))
        plan = Mock(return_value=(3, ((0, 0), (2, 3))))
        policy = Policies(rebind_quote_citations=rebind, plan_citation_pages=plan)
        self.assertIn("跳过无关", play(policy, "checkpoint-pages-flow")[0])
        mapping, size, width, limit, blocked = plan.call_args.args
        self.assertEqual(tuple(mapping), rebind.return_value)
        self.assertEqual((size, width, limit, tuple(blocked)), (2, 3, 2, ()))

    def test_pages_rejects_forbidden_interior(self):
        plan = Mock(return_value=(4, ((0, 0), (2, 4))))
        with self.assertRaisesRegex(ValueError, "禁读"):
            play(Policies(plan_citation_pages=plan), "checkpoint-pages-blocked")

    def test_rebind_flow_preserves_original_sources_and_order(self):
        explain = Mock(return_value=("committed", (0, 2)))
        rebind = Mock(return_value=((0, 2), (2, 1)))
        policy = Policies(explain_quote_outcome=explain, rebind_quote_citations=rebind)
        self.assertIn("第 2、1 行", play(policy, "checkpoint-rebind-flow")[0])
        old, new, ids = rebind.call_args.args
        self.assertEqual(tuple(old), tuple(explain.call_args.args[1]))
        self.assertEqual([src for src, _ in new], ["z", "y", "x", "x"])
        self.assertEqual(ids, (0, 2))

    def test_rebind_rejects_changed_duplicate_counts(self):
        rebind = Mock(return_value=((0, 0), (2, 1)))
        with self.assertRaisesRegex(ValueError, "投递次数"):
            play(Policies(rebind_quote_citations=rebind), "checkpoint-rebind-drift")

    def test_brief_flow_passes_original_inference_hook(self):
        infer = Mock()
        explain = Mock(return_value=("committed", (0, 3)))
        policy = Policies(infer_quote_outcome=infer, explain_quote_outcome=explain)
        self.assertIn("第 0、3 行", play(policy, "checkpoint-brief-flow")[0])
        target, stream, callback = explain.call_args.args
        self.assertIs(callback, infer)
        rows = tuple(stream)
        self.assertEqual(rows[0], ("x", target))
        self.assertEqual(rows[3], ("w", target))

    def test_brief_rejects_skipped_full_check(self):
        policy = Policies(explain_quote_outcome=Mock(return_value=("unknown", None)))
        with self.assertRaisesRegex(ValueError, "全量结论"):
            play(policy, "checkpoint-brief-unknown")

    def test_consensus_flow_keeps_original_reports_when_intersection_empty(self):
        corroborate = Mock(return_value=())
        infer = Mock(return_value=("rejected", (0, 2, 0)))
        policy = Policies(corroborate_quote_audit=corroborate, infer_quote_outcome=infer)
        self.assertIn("证明 a 未提交", play(policy, "checkpoint-consensus-flow")[0])
        attempt, reports = infer.call_args.args
        rows = tuple(reports)
        self.assertEqual(rows, tuple(corroborate.call_args.args[0]))
        self.assertEqual(attempt[0], "a")
        self.assertEqual([row[0] for _, row in rows], ["b", "c"])

    def test_consensus_rejects_majority_vote(self):
        policy = Policies(infer_quote_outcome=Mock(return_value=("committed", (2, 0, 1))))
        with self.assertRaisesRegex(ValueError, "多数解释"):
            play(policy, "checkpoint-consensus-minority")

    def test_corroborate_flow_only_passes_common_evidence(self):
        a = ("a", 8, ("job-7", 4), "append", (4, None))
        c = ("c", 9, ("job-8", 3), "retry", None)
        corroborate = Mock(side_effect=[(c,), (a, c)])
        resolve = Mock(side_effect=["unknown", "committed"])
        policy = Policies(corroborate_quote_audit=corroborate, resolve_quote_commit=resolve)
        self.assertIn("已提交", play(policy, "checkpoint-corroborate-flow")[0])
        self.assertEqual([tuple(call.args[1]) for call in resolve.call_args_list], [(c,), (a, c)])
        self.assertEqual([[src for src, _ in call.args[0]] for call in corroborate.call_args_list],
                         [["x", "y", "z"], ["x", "y", "z", "y"]])

    def test_corroborate_rejects_votes_from_duplicate_delivery(self):
        policy = Policies(corroborate_quote_audit=lambda rows: tuple(dict.fromkeys(r for _, r in rows)))
        with self.assertRaisesRegex(ValueError, "独立证据"):
            play(policy, "checkpoint-corroborate-duplicate")

    def test_ambiguous_flow_checks_empty_then_complete_audit(self):
        def commit(key, rounds, read, decide, cas):
            version, intent, rows = read()
            action, _, receipt = decide(intent, rows)
            cas(version, key, action, receipt)

        resolve = Mock(side_effect=["unknown", "committed"])
        policy = Policies(commit_quote_recovery=commit, resolve_quote_commit=resolve)
        self.assertIn("只写入一次", play(policy, "checkpoint-ambiguous-flow")[0])
        attempt = ("a", 8, ("job-7", 4), "append", (4, None))
        self.assertEqual([(c.args[0], tuple(c.args[1])) for c in resolve.call_args_list],
                         [(attempt, ()), (attempt, (attempt,))])

    def test_ambiguous_rejects_attribution_by_business_key(self):
        policy = Policies(resolve_quote_commit=Mock(return_value="committed"))
        with self.assertRaisesRegex(ValueError, "尝试号不同"):
            play(policy, "checkpoint-ambiguous-peer")

    def test_cas_flow_reconciles_again_after_conflict(self):
        reconcile = Mock(side_effect=[("append", 1, (4, None)), ("clear", 1, None)])

        def commit(key, rounds, read, decide, cas):
            self.assertEqual(rounds, 2)
            for expected in (False, True):
                version, intent, rows = read()
                action, _, receipt = decide(intent, rows)
                self.assertIs(cas(version, key, action, receipt), expected)
            return action

        policy = Policies(commit_quote_recovery=commit, reconcile_quote_intent=reconcile)
        self.assertIn("只清理意图", play(policy, "checkpoint-cas-flow")[0])
        self.assertEqual([tuple(c.args[1]) for c in reconcile.call_args_list],
                         [((2, 7),), ((2, 7), (4, None))])

    def test_cas_rejects_retry_for_replaced_intent(self):
        policy = Policies(commit_quote_recovery=Mock(return_value="retry"))
        with self.assertRaisesRegex(ValueError, "幂等键已变"):
            play(policy, "checkpoint-cas-replaced")

    def test_inflight_flow_checks_only_missing_receipt(self):
        replay = Mock(return_value=((), 1, 3))

        def reconcile(intent, rows, resume, inspect):
            log = tuple(rows)
            resume(log)
            if len(log) == 1:
                self.assertEqual(inspect(*intent), ("done", None))
                return "append", 1, (4, None)
            self.assertEqual(log, ((2, 7), (4, None)))
            return "clear", 1, None

        policy = Policies(resume_quote_chain=replay, reconcile_quote_intent=reconcile)
        self.assertIn("只清理意图", play(policy, "checkpoint-inflight-flow")[0])
        self.assertEqual([c.args[:3] for c in replay.call_args_list], [(6, 7, 3)] * 2)

    def test_inflight_rejects_retry_on_uncertain_status(self):
        policy = Policies(reconcile_quote_intent=Mock(return_value=("retry", 1, None)))
        with self.assertRaisesRegex(ValueError, "不能直接重发"):
            play(policy, "checkpoint-inflight-unknown")

    def test_reprobe_flow_replays_actual_receipts_and_duplicate(self):
        states = ("safe",) * 3 + ("unknown", "risk", "risk")

        def probe(spans, cap, budget, assess, query):
            spans = tuple(spans)
            self.assertEqual((cap, budget), (7, 2))
            self.assertEqual([query(*spans[i]) for i in (2, 4)], [7, None])
            return states

        resume = Mock(return_value=(states, 1, 3))
        policy = Policies(probe_quote_chain=probe, resume_quote_chain=resume)
        self.assertIn("剩一次", play(policy, "checkpoint-reprobe-flow")[0])
        n, cap, budget, rows = resume.call_args.args
        self.assertEqual((n, cap, budget), (6, 7, 3))
        self.assertEqual(tuple(rows), ((2, 7), (4, None), (2, 7)))

    def test_reprobe_rejects_silent_acceptance_of_decreasing_values(self):
        with self.assertRaisesRegex(ValueError, "单调"):
            play(Policies(resume_quote_chain=Mock()), "checkpoint-reprobe-conflict")
        policy = Policies(resume_quote_chain=Mock(side_effect=ValueError))
        self.assertIn("拒绝恢复", play(policy, "checkpoint-reprobe-conflict")[0])

    def test_bisect_flow_uses_reassessment_and_one_exact_probe(self):
        assess = Mock(side_effect=["safe", "unknown", "unknown", "impossible"])
        build = Mock(return_value=assess)

        def probe(spans, cap, budget, prior, query):
            self.assertIs(prior, assess)
            self.assertEqual((cap, budget), (7, 1))
            self.assertEqual([prior(a, b, cap) for a, b in spans],
                             ["safe", "unknown", "unknown", "impossible"])
            self.assertEqual(query(2, 9), 8)
            return "safe", "risk", "risk", "risk"

        policy = Policies(reassess_quote_risk=build, probe_quote_chain=probe)
        self.assertIn("增量 8", play(policy, "checkpoint-bisect-flow")[0])

    def test_bisect_rejects_guessed_answer_without_probe(self):
        probe = Mock(return_value=("safe", "safe", "safe", "unknown", "unknown"))
        with self.assertRaisesRegex(ValueError, "只能补查"):
            play(Policies(probe_quote_chain=probe), "checkpoint-bisect-partial")

    def test_recap_flow_reuses_index_when_cap_changes(self):
        lookup = Mock()
        index = Mock(return_value=lookup)
        assess = Mock(side_effect=["risk", "unknown", "impossible"])
        build = Mock(return_value=assess)
        policy = Policies(index_quote_risks=index, reassess_quote_risk=build)
        self.assertIn("仍待确认", play(policy, "checkpoint-recap-flow")[0])
        steps, old_cap, callback = build.call_args.args
        self.assertEqual((tuple(steps), old_cap), ((2, 5, 9, 12), 4))
        self.assertIs(callback, lookup)
        self.assertEqual([c.args for c in assess.call_args_list], [(2, 9, 6), (2, 9, 7), (2, 12, 99)])

    def test_recap_rejects_lookup_for_empty_gap(self):
        def build(steps, cap, lookup):
            return lambda lo, hi, limit: lookup(lo, hi)

        with self.assertRaisesRegex(ValueError, "首末报价"):
            play(Policies(reassess_quote_risk=build), "checkpoint-recap-gap")

    def test_witness_refuses_unverified_index(self):
        index = Mock()
        policy = Policies(verify_quote_frontier=Mock(return_value=False), index_quote_risks=index)
        with self.assertRaisesRegex(ValueError, "未通过核验"):
            play(policy, "checkpoint-witness-flow")
        index.assert_not_called()

    def test_witness_reuses_verified_report_for_followups(self):
        rows = ((2, 5, 2), (5, 6, 2), (9, 9, None))
        lookup = Mock(side_effect=[(3, rows[2]), (2, rows[0])])
        index = Mock(return_value=lookup)
        verify = Mock(return_value=True)
        policy = Policies(verify_quote_frontier=verify, index_quote_risks=index)
        self.assertIn("至少增加 2", play(policy, "checkpoint-witness-flow")[0])
        self.assertEqual(tuple(verify.call_args.args[3]), rows)
        self.assertEqual(tuple(index.call_args.args[0]), rows)
        self.assertEqual([c.args for c in lookup.call_args_list], [(2, 9), (2, 6)])
        index.assert_called_once()

    def test_omission_flow_rechecks_truncated_report(self):
        report = ((2, 5, 2), (5, 6, 2), (6, 9, 2))
        scan = Mock(return_value=report)
        verify = Mock(side_effect=[True, False])
        policy = Policies(critical_quote_ranges=scan, verify_quote_frontier=verify)
        self.assertIn("前缀漏报", play(policy, "checkpoint-omission-flow")[0])
        self.assertEqual([tuple(c.args[3]) for c in verify.call_args_list], [report, report[1:]])
        for call in verify.call_args_list:
            self.assertIs(call.args[1], scan.call_args.args[1])
            self.assertEqual(tuple(call.args[0]), (2, 5, 6, 9))

    def test_omission_rejects_unconditional_approval(self):
        policy = Policies(verify_quote_frontier=Mock(return_value=True))
        with self.assertRaisesRegex(ValueError, "遗漏"):
            play(policy, "checkpoint-omission-middle")

    def test_frontier_flow_passes_index_and_excludes_terminal(self):
        query = Mock()
        build = Mock(return_value=(5, query))
        scan = Mock(return_value=((2, 5, None), (5, 6, None)))
        policy = Policies(withdraw_quote_ranges=build, critical_quote_ranges=scan)
        self.assertIn("无解", play(policy, "checkpoint-frontier-flow")[0])
        steps, callback, cap = scan.call_args.args
        self.assertEqual(tuple(steps), (2, 5, 6))
        self.assertIs(callback, query)
        self.assertEqual((build.call_args.args[2], cap), (6, 0))

    def test_frontier_rejects_merged_risks(self):
        policy = Policies(critical_quote_ranges=Mock(return_value=((2, 6, 3),)))
        with self.assertRaisesRegex(ValueError, "不能合并"):
            play(policy, "checkpoint-frontier-overlap")

    def test_bundle_flow_compares_singletons_before_joint_withdrawal(self):
        query = Mock(side_effect=[0, 0, 0, 7])
        build = Mock(return_value=(2, query))
        withdraw = Mock(return_value=(2, ((1, 0), (3, 0), (5, 0))))
        policy = Policies(withdraw_quote_ranges=build, quote_withdrawals=withdraw)
        self.assertIn("多花 7", play(policy, "checkpoint-bundle-flow")[0])
        build.assert_called_once()
        self.assertEqual([c.args for c in query.call_args_list], [(1, 1), (3, 3), (5, 5), (1, 3)])

    def test_bundle_rejects_query_state_leak(self):
        query = Mock(side_effect=[7, None, None])
        policy = Policies(withdraw_quote_ranges=Mock(return_value=(2, query)))
        with self.assertRaisesRegex(ValueError, "保持不变"):
            play(policy, "checkpoint-bundle-repeat")

    def test_withdraw_flow_distinguishes_costly_and_impossible_replacement(self):
        classify = Mock(return_value=((1, 5), (), (3, 6)))
        withdraw = Mock(return_value=(5, ((1, 6), (3, 0), (5, None), (6, 0))))
        policy = Policies(classify_release_marks=classify, quote_withdrawals=withdraw)
        self.assertIn("撤回后者无解", play(policy, "checkpoint-withdraw-flow")[0])
        rows, offers, budget = classify.call_args.args
        records, prices, limit = withdraw.call_args.args
        self.assertEqual(tuple(rows), tuple(records))
        self.assertEqual(tuple(offers), tuple(prices))
        self.assertEqual((budget, limit), (2, 2))

    def test_withdraw_rejects_total_instead_of_delta(self):
        withdraw = Mock(return_value=(4, ((2, 0), (5, 5), (6, 0))))
        with self.assertRaisesRegex(ValueError, "增量"):
            play(Policies(quote_withdrawals=withdraw), "checkpoint-withdraw-split")

    def test_essential_flow_classifies_even_when_count_wraps(self):
        count = Mock(return_value=(5, 0, False))
        classify = Mock(return_value=((5,), (1, 3), (6,)))
        policy = Policies(count_release_plans=count, classify_release_marks=classify)
        self.assertIn("必须加固第 5 步", play(policy, "checkpoint-essential-flow")[0])
        rows, offers, budget, modulus = count.call_args.args
        records, prices, limit = classify.call_args.args
        self.assertEqual(tuple(rows), tuple(records))
        self.assertEqual(tuple(offers), tuple(prices))
        self.assertEqual((budget, limit, modulus), (2, 2, 2))

    def test_essential_rejects_mandatory_free_mark(self):
        policy = Policies(classify_release_marks=Mock(return_value=((1,), (), (2, 3))))
        with self.assertRaisesRegex(ValueError, "免费且可以省略"):
            play(policy, "checkpoint-essential-free")

    def test_options_counts_ties_before_display_preferences(self):
        price = Mock(return_value=(5, (5,)))
        count = Mock(return_value=(5, 0, False))
        policy = Policies(price_release_barriers=price, count_release_plans=count)
        self.assertIn("两种方案", play(policy, "checkpoint-options-flow")[0])
        rows, offers, budget = price.call_args.args
        records, prices, limit, modulus = count.call_args.args
        self.assertEqual(tuple(rows), tuple(records))
        self.assertEqual(tuple(offers), tuple(prices))
        self.assertEqual((budget, limit, modulus), (6, 6, 2))

    def test_options_rejects_uniqueness_from_residue(self):
        policy = Policies(count_release_plans=Mock(return_value=(0, 1, True)))
        with self.assertRaisesRegex(ValueError, "不能证明唯一"):
            play(policy, "checkpoint-options-residue")

    def test_tariff_flow_keeps_prices_out_of_unweighted_plan(self):
        harden = Mock(return_value=(5,))
        price = Mock(return_value=(5, (2, 6)))
        policy = Policies(harden_release_marks=harden, price_release_barriers=price)
        self.assertIn("节省 4", play(policy, "checkpoint-tariff-flow")[0])
        rows, marks, budget = harden.call_args.args
        records, offers, limit = price.call_args.args
        self.assertEqual(tuple(rows), tuple(records))
        self.assertEqual((budget, limit), (6, 6))
        self.assertEqual(tuple(marks), ((2, 2), (5, 5), (6, 6), (10, 10)))
        self.assertEqual(tuple(offers), ((2, 2), (5, 9), (6, 3), (10, 0)))

    def test_tariff_rejects_free_plan_for_impossible_budget(self):
        policy = Policies(price_release_barriers=Mock(return_value=(0, ())))
        with self.assertRaisesRegex(ValueError, "无法加固"):
            play(policy, "checkpoint-tariff-unavailable")

    def test_harden_flow_replays_same_plan_and_budget(self):
        tolerance = Mock(return_value=(1, (12, 2, 6)))
        harden = Mock(return_value=(5,))
        policy = Policies(release_tolerance=tolerance, harden_release_marks=harden)
        self.assertIn("最多新增 6", play(policy, "checkpoint-harden-flow")[0])
        for hook in (tolerance, harden):
            rows, marks, budget = hook.call_args.args
            self.assertEqual(tuple(rows), ((1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1), (8, 5, 8)))
            self.assertEqual(tuple(marks), ((2, 2), (5, 5), (6, 6), (10, 10)))
            self.assertEqual(budget, 6)

    def test_harden_rejects_unnecessarily_early_barrier(self):
        policy = Policies(harden_release_marks=Mock(return_value=(1,)))
        with self.assertRaisesRegex(ValueError, "推迟加固"):
            play(policy, "checkpoint-harden-empty")

    def test_tolerance_flow_checks_both_sides_of_limit(self):
        tolerance = Mock(return_value=(1, (12, 2, 6)))
        stress = Mock(side_effect=[(6, 2, 5), (24, 5, 10)])
        policy = Policies(release_tolerance=tolerance, stress_release_marks=stress)
        self.assertIn("最早反例新增 12", play(policy, "checkpoint-tolerance-flow")[0])
        rows, marks, budget = tolerance.call_args.args
        self.assertEqual(budget, 6)
        inputs = tuple(rows), tuple(marks)
        self.assertEqual([call.args[2] for call in stress.call_args_list], [1, 2])
        for call in stress.call_args_list:
            self.assertEqual((tuple(call.args[0]), tuple(call.args[1])), inputs)

    def test_tolerance_rejects_worst_instead_of_first_witness(self):
        policy = Policies(release_tolerance=Mock(return_value=(1, (24, 5, 10))),
                          stress_release_marks=Mock())
        with self.assertRaisesRegex(ValueError, "起点最早"):
            play(policy, "checkpoint-tolerance-flow")

    def test_blackout_flow_passes_optimized_marks(self):
        plan = Mock(return_value=(8, ((3, 3), (8, 8))))
        stress = Mock(return_value=(35, 3, 8))
        policy = Policies(plan_release_marks=plan, stress_release_marks=stress)
        self.assertIn("合计 43", play(policy, "checkpoint-blackout-flow")[0])
        rows, marks, width = stress.call_args.args
        self.assertEqual(tuple(rows), tuple(plan.call_args.args[0]))
        self.assertEqual((tuple(marks), width), (plan.return_value[1], 1))

    def test_blackout_rejects_sum_of_isolated_losses(self):
        stress = Mock(return_value=(8, 5, 10))
        with self.assertRaisesRegex(ValueError, "连续失败"):
            play(Policies(stress_release_marks=stress), "checkpoint-blackout-pair")
        self.assertEqual(stress.call_args.args[2], 2)

    def test_rent_flow_applies_selected_checkpoints(self):
        plan = Mock(return_value=(8, ((3, 3), (8, 8))))
        guard = Mock(return_value=((0, 0, 6), (3, 2, 5), (3, 9, 2), (8, 9, 1)))
        policy = Policies(plan_release_marks=plan, guard_peak_releases=guard)
        self.assertIn("8 个名额步", play(policy, "checkpoint-rent-flow")[0])
        rows, end, limit = plan.call_args.args
        releases, marks = guard.call_args.args
        self.assertEqual((end, limit), (8, 2))
        self.assertEqual(tuple(rows), tuple(releases))
        self.assertEqual(tuple(marks), plan.return_value[1])

    def test_rent_rejects_later_tie(self):
        plan = Mock(return_value=(2, ((3, 3), (5, 5))))
        with self.assertRaisesRegex(ValueError, "字典序"):
            play(Policies(plan_release_marks=plan), "checkpoint-rent-tie")

    def test_rollback_flow_passes_forward_releases_and_confirmed_progress(self):
        release = Mock(return_value=((2, 0, 1), (4, 4, 1)))

        def guard(rows, marks):
            self.assertEqual(tuple(rows), release.return_value)
            self.assertEqual(tuple(marks), ((2, 1), (3, 2), (4, 4)))
            return ((3, 0, 1), (4, 4, 1))

        policy = Policies(release_peak_slots=release, guard_peak_releases=guard)
        self.assertIn("延至第 3 步", play(policy, "checkpoint-rollback-flow")[0])
        self.assertEqual(tuple(release.call_args.args[1]), ((4, 0), (0, 4), (0, 4), (4, 0)))

    def test_rollback_rejects_unmerged_releases(self):
        guard = Mock(return_value=((5, 0, 1), (5, 8, 1), (5, 8, 1)))
        with self.assertRaisesRegex(ValueError, "合并"):
            play(Policies(guard_peak_releases=guard), "checkpoint-rollback-merge")

    def test_return_flow_translates_rollout_ids_into_moves(self):
        def release(state, moves):
            self.assertEqual(state, ((0, 1, 1, 0), (4, 2, 2, 0), (8, 1, 1, 1)))
            self.assertEqual(tuple(moves), ((4, 8), (0, 4), (4, 0), (8, 4)))
            return ((4, 8, 1),)

        policy = Policies(buffer_peak_slots=Mock(return_value=(2, (8,))),
                          rollout_peak_slots=Mock(return_value=(3, 1, 2, 4)),
                          release_peak_slots=release)
        self.assertIn("第 4 步后", play(policy, "checkpoint-return-flow")[0])
        self.assertEqual(policy.rollout_peak_slots.call_args.args[0], ((0, 1), (4, 2), (8, 2)))

    def test_return_rejects_temporary_idle_slot(self):
        policy = Policies(release_peak_slots=Mock(return_value=((0, 4, 1), (2, 0, 1))))
        with self.assertRaisesRegex(ValueError, "复用"):
            play(policy, "checkpoint-return-reuse")

    def test_buffer_flow_rechecks_rollout_with_one_extra_slot(self):
        rollout = Mock(side_effect=[None, (3, 1, 2, 4)])
        buffer = Mock(return_value=(2, (8,)))
        policy = Policies(rollout_peak_slots=rollout, buffer_peak_slots=buffer)
        self.assertIn("可归还", play(policy, "checkpoint-buffer-flow")[0])
        before, after = (call.args for call in rollout.call_args_list)
        self.assertEqual(before[0], ((0, 1), (4, 2), (8, 1)))
        self.assertEqual(after, (((0, 1), (4, 2), (8, 2)), *before[1:]))
        buffer.assert_called_once_with(before[0], *before[2:], {0: 5, 4: 9, 8: 2})

    def test_buffer_rejects_slot_outside_swap_component(self):
        policy = Policies(buffer_peak_slots=Mock(return_value=(1, (8,))))
        with self.assertRaisesRegex(ValueError, "没有参与换位"):
            play(policy, "checkpoint-buffer-isolated")

    def test_rollout_flow_uses_expanded_capacity_and_joint_target(self):
        joint = Mock(return_value=(4, 8, 8, 0))
        rollout = Mock(return_value=(2, 1, 4))
        policy = Policies(joint_peak_slots=joint, rollout_peak_slots=rollout)
        self.assertIn("全程不超额", play(policy, "checkpoint-rollout-flow")[0])
        joint.assert_called_once()
        rollout.assert_called_once_with(((0, 1), (4, 1), (8, 2)), (1, 2, 3, 4),
                                        (0, 4, 8, None), joint.return_value)

    def test_rollout_rejects_consuming_only_free_slot_before_swap(self):
        policy = Policies(rollout_peak_slots=Mock(return_value=(0, 2, 8)))
        with self.assertRaisesRegex(ValueError, "卡住交换"):
            play(policy, "checkpoint-rollout-cycle")

    def test_joint_flow_accepts_all_optimal_ties_on_same_schedule(self):
        for target in (4, 8):
            for tail in ((None, 0), (0, None)):
                marginal = Mock(return_value=(0, 1, 1))
                joint = Mock(return_value=(target, 4, 8, *tail))
                policy = Policies(marginal_peak_slots=marginal, joint_peak_slots=joint)
                self.assertIn("只能让位一次", play(policy, "checkpoint-joint-flow")[0])
                joint.assert_called_once_with(*marginal.call_args.args, (0, 1, 1))

    def test_joint_rejects_greedy_move_that_blocks_second_waiter(self):
        joint = Mock(return_value=(4, 4, 8, 0, None, 0))
        with self.assertRaisesRegex(ValueError, "分片 6"):
            play(Policies(joint_peak_slots=joint), "checkpoint-joint-reroute")

    def test_marginal_flow_evaluates_only_verified_plan(self):
        verify = Mock(return_value="optimal")
        marginal = Mock(return_value=(0, 1, 2, None))
        policy = Policies(verify_peak_schedule=verify, marginal_peak_slots=marginal)
        self.assertIn("末批扩容无效", play(policy, "checkpoint-marginal-flow")[0])
        marginal.assert_called_once_with(*verify.call_args.args[:3])
        self.assertEqual(verify.call_args.args[3:], (frozenset(), ((0, 3, 1),)))
        verify.return_value = "inconclusive"
        with self.assertRaisesRegex(ValueError, "最优值"):
            play(policy, "checkpoint-marginal-flow")
        marginal.assert_called_once()

    def test_marginal_rejects_forward_only_moves(self):
        policy = Policies(marginal_peak_slots=Mock(return_value=(None, None, 0)))
        with self.assertRaisesRegex(ValueError, "提前"):
            play(policy, "checkpoint-marginal-backward")

    def test_certify_flow_adds_evidence_without_changing_schedule(self):
        plan = (0, None, 8, None, 4, None)
        proof = (frozenset({0}), ((0, 1, 1), (2, 3, 1)))
        assign, pack = Mock(return_value=plan), Mock(return_value=proof)
        verify = Mock(side_effect=["inconclusive", "optimal"])
        policy = Policies(assign_peak_bursts=assign, pack_peak_deficits=pack, verify_peak_schedule=verify)
        self.assertIn("确认最优", play(policy, "checkpoint-certify-flow")[0])
        assign.assert_called_once()
        pack.assert_called_once_with(*assign.call_args.args)
        self.assertEqual([call.args for call in verify.call_args_list], [
            (*assign.call_args.args, plan, proof[0], proof[1][:k]) for k in (1, 2)
        ])

    def test_certify_rejects_count_only_verdict(self):
        policy = Policies(verify_peak_schedule=Mock(return_value="optimal"))
        with self.assertRaisesRegex(ValueError, "重复计数"):
            play(policy, "checkpoint-certify-duplicate")

    def test_deficit_flow_uses_same_jobs_for_all_three_checks(self):
        assign = Mock(return_value=(0, None, 8, None, None))
        overload = Mock(return_value=(frozenset({5}), (0, 1, 1)))
        pack = Mock(return_value=(frozenset({5}), ((0, 1, 1), (2, 3, 1))))
        policy = Policies(assign_peak_bursts=assign, peak_overload=overload, pack_peak_deficits=pack)
        self.assertIn("三条未安排", play(policy, "checkpoint-deficit-flow")[0])
        assign.assert_called_once()
        overload.assert_called_once_with(*assign.call_args.args)
        pack.assert_called_once_with(*assign.call_args.args)
        self.assertEqual(pack.call_args.args[1][-1], (5, 2, 4))

    def test_deficit_rejects_redundant_split_when_middle_is_full(self):
        pack = Mock(return_value=(frozenset(), ((0, 1, 1), (2, 3, 1))))
        with self.assertRaisesRegex(ValueError, "减少证据条数"):
            play(Policies(pack_peak_deficits=pack), "checkpoint-deficit-merge")

    def test_overload_flow_compares_schedule_and_lower_bound(self):
        assign = Mock(return_value=(None, 5, 2, None, None))
        overload = Mock(return_value=(frozenset({0}), (0, 2, 2)))
        policy = Policies(assign_peak_bursts=assign, peak_overload=overload)
        self.assertIn("至少三条", play(policy, "checkpoint-overload-flow")[0])
        assign.assert_called_once()
        overload.assert_called_once_with(*assign.call_args.args)
        overload.return_value = (frozenset({0}), (0, 2, 3))
        with self.assertRaisesRegex(ValueError, "重复算入"):
            play(policy, "checkpoint-overload-flow")

    def test_overload_rejects_combining_disjoint_shortages(self):
        policy = Policies(peak_overload=Mock(return_value=(frozenset(), (0, 3, 2))))
        with self.assertRaisesRegex(ValueError, "两端各缺"):
            play(policy, "checkpoint-overload-split")

    def test_deadline_flow_assigns_slots_from_shared_window(self):
        batches = ((10, 1), (11, 1), (14, 2))
        plan = Mock(return_value=(batches, 1))
        assign = Mock(return_value=(None, 14, 10, 14, 11))
        policy = Policies(plan_peak_bursts=plan, assign_peak_bursts=assign)
        self.assertIn("分片 8 暂无名额", play(policy, "checkpoint-deadline-flow")[0])
        plan.assert_called_once_with((8, 8, 9, 9), (1, 4, 4), 10, 10, 1, 1, 5)
        assign.assert_called_once_with(batches, (
            (8, 10, 20), (1, 10, 15), (7, 10, 11), (2, 10, 15), (4, 10, 14),
        ))

    def test_deadline_rejects_request_at_expiry(self):
        assign = Mock(return_value=(None, None, 1, 1))
        with self.assertRaisesRegex(ValueError, "已过期"):
            play(Policies(assign_peak_bursts=assign), "checkpoint-deadline-tie")

    def test_burst_flow_checks_second_window_after_first_grant(self):
        forecast = Mock(return_value=((13, 15), (17, 19)))
        plan = Mock(return_value=(((13, 1),), 1))

        def limit(events, window, numerator, denominator):
            self.assertEqual((window, numerator, denominator), (10, 1, 1))
            self.assertEqual(tuple(events), (
                (0, "original"), (3, "retry"), (5, "original"), (7, "retry"),
                (9, "original"), (13, "retry"), (17, "retry"),
            ))
            return iter((("retry", 2, 2), ("defer", 1, 1)))

        policy = Policies(forecast_peak_retries=forecast, plan_peak_bursts=plan, limit_peak_retries=limit)
        self.assertIn("只能安排一条", play(policy, "checkpoint-burst-flow")[0])
        plan.assert_called_once_with(*forecast.call_args.args, 2)

    def test_burst_rejects_split_batch(self):
        plan = Mock(return_value=(((10, 1), (11, 1), (14, 1), (14, 1)), 2))
        with self.assertRaisesRegex(ValueError, "合并为一批"):
            play(Policies(plan_peak_bursts=plan), "checkpoint-burst-batch")

    def test_forecast_flow_probes_each_time_from_same_history(self):
        probes = []

        def limit(events, window, numerator, denominator):
            self.assertEqual((window, numerator, denominator), (10, 1, 1))
            history = tuple(events)
            probes.append(history)
            decision = "retry" if history[-1][0] in (13, 14, 17, 18) else "defer"
            return iter([(decision, 0, 0)])

        forecast = Mock(return_value=((13, 15), (17, 19)))
        policy = Policies(forecast_peak_retries=forecast, limit_peak_retries=limit)
        self.assertIn("独立试算", play(policy, "checkpoint-forecast-flow")[0])
        forecast.assert_called_once_with((5, 9), (3, 7), 11, 10, 1, 1)
        self.assertEqual([p[-1] for p in probes], [(t, "retry") for t in range(11, 20)])
        self.assertTrue(all(p[:-1] == probes[0][:-1] for p in probes))

    def test_forecast_rejects_split_at_simultaneous_expiry(self):
        forecast = Mock(return_value=((8, 12), (12, 15), (16, 18)))
        with self.assertRaisesRegex(ValueError, "同时过期"):
            play(Policies(forecast_peak_retries=forecast), "checkpoint-forecast-tie")

    def test_amplify_flow_shares_one_window_across_failures(self):
        triage = Mock(side_effect=[("retry", ()), ("retry", ()), ("inspect", ())])

        def limit(events, window, numerator, denominator):
            self.assertEqual((window, numerator, denominator), (10, 1, 2))
            self.assertEqual(list(events), [(0, "original")] * 3 + [(1, "retry"), (1, "retry"), (1, "inspect")])
            return iter((("original", 1, 0), ("original", 2, 0), ("original", 3, 0),
                         ("retry", 3, 1), ("defer", 3, 1), ("inspect", 3, 1)))

        policy = Policies(triage_peak_failure=triage, limit_peak_retries=limit)
        self.assertIn("第二条重试建议推迟", play(policy, "checkpoint-amplify-flow")[0])
        self.assertEqual([c.args[1] for c in triage.call_args_list], [False, False, True])

    def test_amplify_rejects_early_retry_expiration(self):
        rows = [("original", 1, 0), ("retry", 1, 1), ("original", 1, 0),
                ("retry", 1, 1), ("defer", 1, 1)]
        with self.assertRaisesRegex(ValueError, "第 13 毫秒"):
            play(Policies(limit_peak_retries=Mock(return_value=iter(rows))), "checkpoint-amplify-expiry")

    def test_triage_flow_preserves_stage_group_and_cleanup_origin(self):
        def stage(start, stop, rows, save, publish, discard):
            with self.assertRaises(ExceptionGroup) as main:
                save(*next(rows))
            with self.assertRaises(ConnectionResetError) as cleanup:
                discard()
            raise ExceptionGroup("暂存失败", [main.exception, cleanup.exception])

        triage = Mock(return_value=("inspect", (
            ((0, 0), "transient"), ((0, 1), "invalid"), ((1,), "cleanup"),
        )))
        policy = Policies(stage_peak_trials=stage, triage_peak_failure=triage)
        self.assertIn("未自动重试", play(policy, "checkpoint-triage-flow")[0])
        triage.assert_called_once()
        group, failed = triage.call_args.args
        self.assertIs(failed, True)
        self.assertEqual(tuple(map(type, group.exceptions[0].exceptions)), (TimeoutError, ValueError))
        self.assertIsInstance(group.exceptions[1], ConnectionResetError)

    def test_triage_rejects_retry_when_cleanup_timed_out(self):
        triage = Mock(return_value=("retry", (((0,), "transient"), ((1,), "transient"))))
        with self.assertRaisesRegex(ValueError, "清理超时"):
            play(Policies(triage_peak_failure=triage), "checkpoint-triage-pair")

    def test_stage_flow_discards_first_fragment_before_retry(self):
        from .lab564_splice_peak_trials import SpliceConflict

        def splice(left, start, right):
            yield start, next(right)
            if next(right) != left[0]:
                raise SpliceConflict(2)
            yield 2, 0

        def stage(start, stop, rows, save, publish, discard):
            self.assertEqual((start, stop), (1, 3))
            save(*next(rows))
            try:
                save(*next(rows))
            except SpliceConflict:
                discard()
                raise
            self.assertIsNone(next(rows, None))
            publish()
            return 2

        policy = Policies(splice_peak_trials=splice, stage_peak_trials=stage)
        self.assertIn("一次发布", play(policy, "checkpoint-stage-flow")[0])

    def test_stage_rejects_publication_before_end(self):
        def early(start, stop, rows, save, publish, discard):
            save(*next(rows))
            publish()
            return 1

        with self.assertRaisesRegex(ValueError, "正常结束"):
            play(Policies(stage_peak_trials=early), "checkpoint-stage-late")

    def test_splice_flow_passes_local_references_and_expands_global_rows(self):
        def relocate(start, rows, fetch):
            self.assertEqual(start, 1)
            b, _, _, _, c, _, _ = list(rows)
            return enumerate((b[1], 0, fetch(0), 0, c[1], 4, 2))

        def splice(left, start, right):
            a, b, _ = left
            local = tuple(right)
            self.assertEqual(local, (b, 0, a, 0, local[4], 4, 2))
            return enumerate((0, 1, local[4], 5, 0), 3)

        def expand(rows):
            data = dict(rows)
            self.assertEqual(list(data), list(range(8)))
            return iter(data[i] for i in (0, 1, 1, 0, 1, 5, 5, 0))

        policy = Policies(relocate_peak_trials=relocate, splice_peak_trials=splice, expand_peak_trials=expand)
        self.assertIn("只追加五条", play(policy, "checkpoint-splice-flow")[0])

    def test_splice_rejects_equal_offsets_with_different_targets(self):
        policy = Policies(splice_peak_trials=Mock(return_value=iter(())))
        with self.assertRaisesRegex(ValueError, "引用数字"):
            play(policy, "checkpoint-splice-conflict")

    def test_relocate_flow_passes_local_offsets_to_expander(self):
        def relocate(start, rows, fetch):
            self.assertEqual(start, 3)
            old = list(rows)
            self.assertEqual(old[4], (7, 4))
            return enumerate((fetch(1), old[1][1], fetch(0), 0, 1, 2))

        def expand(rows):
            data = list(rows)
            self.assertEqual(data[3:], [(3, 0), (4, 1), (5, 2)])
            return iter([value for _, value in data[:3]] * 2)

        policy = Policies(relocate_peak_trials=relocate, expand_peak_trials=expand)
        self.assertIn("只回查两条", play(policy, "checkpoint-relocate-flow")[0])

    def test_relocate_rejects_reused_old_offset(self):
        def relocate(start, rows, fetch):
            return enumerate((fetch(1), fetch(0), 1))

        with self.assertRaisesRegex(ValueError, "不同记录"):
            play(Policies(relocate_peak_trials=relocate), "checkpoint-relocate-collision")

    def test_expand_flow_checks_absolute_positions(self):
        def intern(history, append):
            self.assertEqual(history, ())
            return lambda i, row: append(i, {1: 0, 3: 2, 4: 0}.get(i, row))

        def expand(rows):
            a, zero, b, two, last = list(rows)
            self.assertEqual((zero, two, last), ((1, 0), (3, 2), (4, 0)))
            return iter((a[1], a[1], b[1], b[1], a[1]))

        policy = Policies(intern_peak_trials=intern, expand_peak_trials=expand)
        self.assertIn("A、A、B、B、A", play(policy, "checkpoint-expand-flow")[0])

    def test_expand_rejects_read_ahead_after_indirect_reference(self):
        from .lab562_expand_peak_trials import BadTrialRow

        def expand(rows):
            a, _, b, _, _ = list(rows)
            yield from (a[1], a[1], b[1])
            raise BadTrialRow(3)

        with self.assertRaisesRegex(ValueError, "预读"):
            play(Policies(expand_peak_trials=expand), "checkpoint-expand-indirect")

    def test_intern_flow_preserves_absolute_offsets(self):
        def intern(history, append):
            self.assertEqual(history, ((set(), {1}, None),) * 2)
            return lambda i, entry: append(i, {3: 0, 4: 2}.get(i, entry))

        def extend(history, run, write):
            entries = []
            advice = run(entries.append)
            self.assertEqual(tuple(entries[:2]), history)
            self.assertEqual(entries[3:], [history[0], entries[2]])
            for i in (2, 3, 4):
                write(i, entries[i])
            return advice, len(entries)

        policy = Policies(intern_peak_trials=intern, extend_peak_history=extend)
        self.assertIn("引用 0、引用 2", play(policy, "checkpoint-intern-flow")[0])

    def test_intern_drift_rejects_ignored_none(self):
        policy = Policies(intern_peak_trials=lambda history, append: append)
        with self.assertRaisesRegex(ValueError, "None"):
            play(policy, "checkpoint-intern-drift")

    def test_extend_flow_uses_updated_snapshot_after_timeout(self):
        snapshots = []
        empty, both, one = frozenset(), frozenset({1, 5}), frozenset({1})
        a, b = (empty, both, (1, 5)), (empty, one, None)

        def extend(history, run, append):
            snapshots.append(history)
            return run(lambda entry: append(len(history), entry)), 3

        def replay(logged, revision, saved, history):
            self.assertEqual(history, snapshots[-1])
            self.assertEqual(revision, saved)

            def scripted(live):
                if history == (a,):
                    logged((empty, one, live(empty, one)))
                    live(empty, both)
                    self.fail("第三条应中断")
                logged((empty, both, live(empty, both)))
                return ()
            return scripted

        policy = Policies(extend_peak_history=extend, record_peak_trials=lambda search, emit: emit,
                          replay_peak_trials=replay)
        self.assertIn("A、B、A", play(policy, "checkpoint-extend-flow")[0])
        self.assertEqual(snapshots, [(a,), (a, b)])

    def test_extend_rejects_ignored_result_change(self):
        policy = Policies(extend_peak_history=Mock(return_value=(None, 1)))
        with self.assertRaisesRegex(ValueError, "比对历史结果"):
            play(policy, "checkpoint-extend-conflict")

    def test_record_flow_replays_duplicate_query_before_new_trial(self):
        empty, both = frozenset(), frozenset({1, 5})
        entry = (empty, both, (1, 5))

        class Exhausted(Exception):
            pass

        def record(search, append):
            def run(live):
                answer = live(empty, both)
                replies = iter([answer, answer])

                def scripted(r, k):
                    if k != both:
                        raise Exhausted
                    append(entry)
                    return next(replies)

                return search(scripted)
            return run

        def meter(search, live, budget):
            self.assertEqual(budget, 1)
            try:
                return "found", search(live), 1
            except Exhausted:
                return "exhausted", None, 1

        def resume(search, revision, saved, history):
            self.assertEqual(history, (entry, entry))
            return lambda live: search(lambda r, k: (1, 5) if k == both else live(r, k))

        replay = Mock(side_effect=resume)
        policy = Policies(record_peak_trials=record, meter_peak_trials=meter, replay_peak_trials=replay)
        self.assertIn("记录两次", play(policy, "checkpoint-record-flow")[0])
        self.assertEqual(replay.call_args.args[-1], (entry, entry))

    def test_record_failure_rejects_unlogged_delivery(self):
        policy = Policies(record_peak_trials=lambda search, append: search)
        with self.assertRaisesRegex(ValueError, "不得交付"):
            play(policy, "checkpoint-record-failure")

    def test_prefix_flow_meters_only_new_query(self):
        def replay(search, revision, saved, history):
            self.assertEqual(revision, saved)
            self.assertEqual(history, ((set(), {1, 5}, (1, 5)),))
            return lambda live: search(lambda r, k: (1, 5) if k == {1, 5} else live(r, k))

        def meter(resume, live, budget):
            self.assertEqual(budget, 1)
            return "found", resume(live), 1

        policy = Policies(replay_peak_trials=replay, meter_peak_trials=meter)
        self.assertIn("仅新增一次", play(policy, "checkpoint-prefix-flow")[0])

    def test_prefix_drift_rejects_silent_fallback(self):
        policy = Policies(replay_peak_trials=lambda search, *args: search)
        with self.assertRaisesRegex(ValueError, "拒绝回放"):
            play(policy, "checkpoint-prefix-drift")

    def test_meter_flow_retries_with_two_calls_after_exhaustion(self):
        def scripted_rank(review, keep, costs, limit, trial):
            self.assertEqual(trial(review, keep), (1, 5))
            self.assertIsNone(trial(review, keep - {5}))
            return (("keep", 5),)

        rank = Mock(side_effect=scripted_rank)

        def meter(search, explain, budget):
            if budget == 1:
                explain(frozenset(), frozenset({1, 5}))
                return ("exhausted", None, 1)
            return ("found", search(explain), 2)

        policy = Policies(rank_peak_relief=rank, meter_peak_trials=meter)
        self.assertIn("两次试算", play(policy, "checkpoint-meter-flow")[0])
        self.assertEqual(rank.call_count, 1)
        self.assertEqual(rank.call_args.args[:-1], (set(), {1, 5}, {("keep", 5): 1}, 1))

    def test_meter_rejects_false_infeasibility(self):
        policy = Policies(rank_peak_relief=Mock(), meter_peak_trials=Mock(return_value=("infeasible", None, 1)))
        with self.assertRaisesRegex(ValueError, "不能断言无解"):
            play(policy, "checkpoint-meter-flow")

    def test_penalty_flow_compares_limits_on_same_proof(self):
        chain = Mock(return_value=(1, 5))

        def rank(review, keep, costs, limit, explain):
            self.assertEqual(explain(review, keep), (1, 5))
            self.assertEqual(costs, {("keep", 1): 5, ("keep", 5): 1, ("keep", 6): 2})
            return (("keep", 1),) if limit == 1 else (("keep", 5), ("keep", 6))

        policy = Policies(rank_peak_relief=rank, explain_peak_conflict=chain)
        self.assertIn("合计 3 分", play(policy, "checkpoint-penalty-flow")[0])
        self.assertEqual(chain.call_count, 2)
        self.assertEqual(*chain.call_args_list)

    def test_penalty_forbids_even_trial_removal_of_locked_request(self):
        def rank(review, keep, costs, limit, explain):
            return explain(review, keep - {1})

        with self.assertRaisesRegex(ValueError, "受保护"):
            play(Policies(rank_peak_relief=rank), "checkpoint-penalty-locked")

    def test_relief_flow_passes_trials_to_same_chain_checker(self):
        explain = Mock(side_effect=[(1, 5), (1, 5, 2, 6), None])

        def suggest(review, keep, trial):
            self.assertEqual(trial(review, keep), (1, 5))
            self.assertEqual(trial(review, keep - {5}), (1, 5, 2, 6))
            self.assertIsNone(trial(review, keep - {1}))
            return frozenset({("keep", 1)})

        policy = Policies(suggest_peak_relief=suggest, explain_peak_conflict=explain)
        self.assertIn("原要求未变", play(policy, "checkpoint-relief-flow")[0])
        self.assertEqual([c.args[-1] for c in explain.call_args_list], [{1, 5, 6}, {1, 6}, {5, 6}])
        self.assertTrue(all(c.args[:-1] == explain.call_args.args[:-1] for c in explain.call_args_list))

    def test_relief_rejects_withdrawing_wrong_requirement(self):
        policy = Policies(suggest_peak_relief=Mock(return_value=frozenset({("keep", 8)})))
        with self.assertRaisesRegex(ValueError, "两类要求"):
            play(policy, "checkpoint-relief-overlap")

    def test_chain_flow_rechecks_explanation_when_request_changes(self):
        constrain = Mock(side_effect=[None, frozenset({1, 2, 6})])
        explain = Mock(side_effect=[(1, 5, 2, 6), None])
        policy = Policies(constrain_peak_plan=constrain, explain_peak_conflict=explain)
        self.assertIn("1 → 5 → 2 → 6", play(policy, "checkpoint-chain-flow")[0])
        self.assertEqual(explain.call_args_list, constrain.call_args_list)
        self.assertEqual([c.args[-1] for c in explain.call_args_list], [{1, 6}, {3, 4}])

    def test_chain_rejects_input_order_tie_break(self):
        policy = Policies(explain_peak_conflict=Mock(return_value=(1, 6, 3, 7)))
        with self.assertRaisesRegex(ValueError, "字典序"):
            play(policy, "checkpoint-chain-tie")

    def test_pins_flow_checks_both_requests_on_same_proof(self):
        classify = Mock(return_value=(frozenset(), frozenset(range(1, 7)), frozenset()))
        constrain = Mock(side_effect=[None, frozenset({1, 2, 6})])
        policy = Policies(classify_peak_reviews=classify, constrain_peak_plan=constrain)
        self.assertIn("不能同时保留 1 和 6", play(policy, "checkpoint-pins-flow")[0])
        self.assertEqual([c.args for c in constrain.call_args_list], [
            (*classify.call_args.args, frozenset(), frozenset(keep))
            for keep in ({1, 6}, {3, 4})
        ])

    def test_pins_rejects_plan_over_original_budget(self):
        policy = Policies(constrain_peak_plan=Mock(return_value=frozenset({8})))
        with self.assertRaisesRegex(ValueError, "超出原预算"):
            play(policy, "checkpoint-pins-budget")

    def test_roles_flow_distinguishes_selected_from_required(self):
        recover = Mock(return_value=(2, 3))
        classify = Mock(return_value=tuple(map(frozenset, ({3}, {2, 4}, {1}))))
        policy = Policies(recover_peak_plan=recover, classify_peak_reviews=classify)
        self.assertIn("都复查 3", play(policy, "checkpoint-roles-flow")[0])
        classify.assert_called_once_with(*recover.call_args.args)
        classify.return_value = ({2, 3}, set(), {1, 4})
        with self.assertRaisesRegex(ValueError, "共同选择"):
            play(policy, "checkpoint-roles-flow")

    def test_roles_chain_keeps_zero_share_conflicts(self):
        classify = Mock(return_value=(set(), {1, 2, 3}, {4}))
        with self.assertRaisesRegex(ValueError, "零份额"):
            play(Policies(classify_peak_reviews=classify), "checkpoint-roles-chain")
        self.assertEqual(classify.call_args.args[-1], (1, 1, 0))

    def test_cut_flow_accepts_both_allocations_and_skips_zero_shares(self):
        for shares, first in (((1, 0, 1), {2, 3}), ((0, 1, 1), {1, 3})):
            recover = Mock(return_value=(3, 5))
            verify = Mock(return_value="optimal")
            policy = Policies(rebalance_peak_proof=Mock(return_value=shares),
                              recover_peak_plan=recover, verify_peak_cost=verify)
            self.assertIn("最低费用为 2", play(policy, "checkpoint-cut-flow")[0])
            self.assertEqual(recover.call_args.args[-1], shares)
            costs, plan, proof, feasible = verify.call_args.args
            self.assertEqual(plan, (3, 5))
            self.assertEqual(tuple(proof), ((first, Fraction(1)), ({5, 4}, Fraction(1))))
            self.assertTrue(feasible(frozenset(costs).difference(plan)))
            self.assertFalse(feasible(frozenset({1, 3})))

    def test_cut_gap_rejects_unproven_plan(self):
        policy = Policies(recover_peak_plan=Mock(return_value=(1, 3)))
        with self.assertRaisesRegex(ValueError, "增广路径"):
            play(policy, "checkpoint-cut-gap")

    def test_rebalance_flow_verifies_new_shares(self):
        scale = Mock(return_value=(Fraction(2, 3), 2, (1,)))
        rebalance = Mock(return_value=(1, 2))
        verify = Mock(return_value="optimal")
        policy = Policies(rescale_peak_proof=scale, rebalance_peak_proof=rebalance, verify_peak_cost=verify)
        self.assertIn("下界为 3", play(policy, "checkpoint-rebalance-flow")[0])
        rebalance.assert_called_once_with({1: 1, 3: 2}, {2: 3}, ((1, 2), (3, 2)))
        costs, plan, proof, feasible = verify.call_args.args
        self.assertEqual((costs, plan), ({1: 1, 2: 3, 3: 2}, (2,)))
        self.assertEqual(tuple(proof), (({1, 2}, Fraction(1)), ({2, 3}, Fraction(2))))
        self.assertTrue(feasible(frozenset({1, 3})))
        self.assertFalse(feasible(frozenset({2, 3})))

    def test_rebalance_rejects_greedy_allocation(self):
        policy = Policies(rebalance_peak_proof=Mock(return_value=(3, 1, 0)))
        with self.assertRaisesRegex(ValueError, "让出"):
            play(policy, "checkpoint-rebalance-reroute")

    def test_rescale_flow_passes_new_shares_to_verifier(self):
        reprice = Mock(return_value=iter(["inconclusive"]))
        scale = Mock(return_value=(Fraction(4, 3), Fraction(4), (1, 2, 3)))
        verify = Mock(return_value="optimal")
        policy = Policies(reprice_peak_proof=reprice, rescale_peak_proof=scale, verify_peak_cost=verify)
        self.assertIn("仍为最低", play(policy, "checkpoint-rescale-flow")[0])
        self.assertEqual(reprice.call_args.args[0], {1: 2, 2: 3, 3: 2})
        costs, plan, adjusted, feasible = verify.call_args.args
        self.assertEqual((costs, plan), ({1: 2, 2: 4, 3: 2}, (2,)))
        self.assertEqual(tuple(adjusted), (({1, 2}, 2), ({2, 3}, 2)))
        self.assertEqual([v for _, v in scale.call_args.args[1]], [Fraction(3, 2)] * 2)
        self.assertTrue(feasible(frozenset({1, 3})))
        self.assertFalse(feasible(frozenset({1, 2})))

    def test_rescale_rejects_counting_shared_charges_twice(self):
        policy = Policies(rescale_peak_proof=Mock(return_value=(Fraction(2, 3), 4, (1,))))
        with self.assertRaisesRegex(ValueError, "只计每组一次"):
            play(policy, "checkpoint-rescale-tight")

    def test_reprice_flow_compares_atomic_batches_to_full_checks(self):
        states = ["inconclusive", "invalid", "optimal"]
        verify = Mock(side_effect=states)
        reprice = Mock(return_value=iter(states))
        policy = Policies(verify_peak_cost=verify, reprice_peak_proof=reprice)
        self.assertIn("恢复最优性", play(policy, "checkpoint-reprice-flow")[0])
        self.assertEqual([c.args[0] for c in verify.call_args_list],
                         [{1: 2, 2: 4, 3: 2}, {1: 1, 2: 4, 3: 2}, {1: 2, 2: 3, 3: 2}])
        costs, plan, proof, updates = reprice.call_args.args
        self.assertEqual((costs, plan), ({1: 2, 2: 3, 3: 2}, (2,)))
        entries = tuple(proof)
        self.assertEqual([tuple(c.args[2]) for c in verify.call_args_list], [entries] * 3)
        self.assertEqual(tuple(updates)[-1], ((1, 2), (2, 5), (2, 3)))

    def test_reprice_rejects_partial_recovery(self):
        policy = Policies(reprice_peak_proof=Mock(return_value=iter(["invalid", "optimal", "optimal"])))
        with self.assertRaisesRegex(ValueError, "只修复一个"):
            play(policy, "checkpoint-reprice-recover")

    def test_peakcost_flow_strengthens_proof_without_replanning(self):
        plan = Mock(return_value=(2,))
        shares = []

        def verify(costs, chosen, proof, feasible):
            self.assertEqual(chosen, (2,))
            self.assertTrue(feasible(frozenset({1, 3})))
            for group, share in proof:
                self.assertFalse(feasible(group))
                shares.append(share)
            return "optimal" if len(shares) == 4 else "inconclusive"

        policy = Policies(plan_peak_rechecks=plan, verify_peak_cost=verify)
        self.assertIn("确认费用最低", play(policy, "checkpoint-peakcost-flow")[0])
        plan.assert_called_once()
        self.assertEqual(shares, [1, 1, Fraction(3, 2), Fraction(3, 2)])

    def test_peakcost_rejects_double_counted_lower_bound(self):
        policy = Policies(verify_peak_cost=Mock(return_value="optimal"))
        with self.assertRaisesRegex(ValueError, "共享编号"):
            play(policy, "checkpoint-peakcost-overlap")

    def test_peakplan_flow_requests_new_conflict_after_exclusion(self):
        reduce = Mock(side_effect=[(1, 2), (2, 3), None])

        def plan(costs, inspect):
            self.assertEqual(costs, {1: 2, 2: 3, 3: 2})
            for ids in ((1, 2, 3), (2, 3), (1, 3)):
                inspect(frozenset(ids))
            return (2,)

        policy = Policies(reduce_peak_conflict=reduce, plan_peak_rechecks=plan)
        self.assertIn("仍需核实", play(policy, "checkpoint-peakplan-flow")[0])
        self.assertEqual([c.args[0] for c in reduce.call_args_list], [(1, 2, 3), (2, 3), (1, 3)])
        feasible = reduce.call_args.args[1]
        self.assertFalse(feasible(frozenset({2, 3})))
        self.assertTrue(feasible(frozenset({1, 3})))

    def test_peakplan_tie_rejects_extra_recheck(self):
        policy = Policies(plan_peak_rechecks=Mock(return_value=(1, 3)))
        with self.assertRaisesRegex(ValueError, "条数更少"):
            play(policy, "checkpoint-peakplan-tie")

    def test_peakcore_flow_releases_omitted_evidence(self):
        required = Mock(side_effect=[(None, None, False), None, None, (False, False), (False, False)])

        def reduce(ids, compatible):
            self.assertEqual(ids, (1, 2, 3))
            for group in (ids, (1, 2), (1,), (2,)):
                self.assertEqual(compatible(frozenset(group)), len(group) == 1)
            return (1, 2)

        policy = Policies(required_peak_outcomes=required, reduce_peak_conflict=reduce)
        self.assertIn("超过目标", play(policy, "checkpoint-peakcore-flow")[0])
        self.assertEqual([c.args[1:3] for c in required.call_args_list],
                         [(0, (2, 2, 5)), (4, ()), (4, (5,)), (2, (2, 5)), (2, (2, 5))])

    def test_peakcore_order_rejects_shorter_alternative(self):
        policy = Policies(reduce_peak_conflict=Mock(return_value=(8,)))
        with self.assertRaisesRegex(ValueError, "先试删"):
            play(policy, "checkpoint-peakcore-order")

    def test_peakmust_flow_rejects_copying_one_supporting_scenario(self):
        example = (True, False, True, True, False)
        witness = Mock(return_value=(example, (False,) * 5))
        required = Mock(side_effect=[example, (True, None, None, None, False)])
        policy = Policies(witness_pending_peaks=witness, required_peak_outcomes=required)
        with self.assertRaisesRegex(ValueError, "必要条件"):
            play(policy, "checkpoint-peakmust-flow")
        self.assertIn("两种搭配", play(policy, "checkpoint-peakmust-flow")[0])
        self.assertEqual(witness.call_args, required.call_args)
        self.assertEqual(required.call_args.args, (16, 0, (7, 4, 2, 2, 1), Fraction(11, 16)))

    def test_peakmust_pair_distinguishes_flexible_from_impossible(self):
        policy = Policies(required_peak_outcomes=Mock(return_value=(None, None)))
        with self.assertRaisesRegex(ValueError, "无解"):
            play(policy, "checkpoint-peakmust-pair")

    def test_peakproof_flow_preserves_observed_hit(self):
        def stop(total, hit, plan, claim, budget, probe):
            self.assertEqual((total, hit, claim, budget), (12, 0, Fraction(5, 12), 1))
            self.assertTrue(probe(plan[0][0]))
            return "pending", 1

        witness = Mock(return_value=((False, False), (False, True)))
        policy = Policies(stop_peak_review=stop, witness_pending_peaks=witness)
        self.assertIn("均为假设", play(policy, "checkpoint-peakproof-flow")[0])
        witness.assert_called_once_with(12, 5, (4, 3), Fraction(5, 12))

    def test_peakproof_tie_rejects_noncanonical_support(self):
        witness = Mock(return_value=((True, False, False), (False,) * 3))
        with self.assertRaisesRegex(ValueError, "第一位"):
            play(Policies(witness_pending_peaks=witness), "checkpoint-peakproof-tie")

    def test_peakstop_flow_checks_actual_probe_count(self):
        rank = Mock(return_value=((1,), (6,), (10,)))

        def stop(total, hit, plan, claim, budget, probe):
            self.assertEqual((total, hit, claim, budget), (12, 0, Fraction(5, 12), 3))
            self.assertEqual(plan, (((1,), 5), ((6,), 4), ((10,), 3)))
            self.assertFalse(probe((1,)))
            return "impossible", 1

        policy = Policies(rank_missing_peaks=rank, stop_peak_review=stop)
        self.assertIn("节省两次", play(policy, "checkpoint-peakstop-flow")[0])
        fake = Policies(rank_missing_peaks=rank, stop_peak_review=Mock(return_value=("impossible", 1)))
        with self.assertRaisesRegex(ValueError, "首组"):
            play(fake, "checkpoint-peakstop-flow")

    def test_peakstop_hole_requires_no_reads(self):
        policy = Policies(stop_peak_review=lambda *args: args[-1]((6,)))
        with self.assertRaisesRegex(ValueError, "不应继续查询"):
            play(policy, "checkpoint-peakstop-hole")

    def test_peakrank_flow_sends_only_budgeted_samples(self):
        rank = Mock(return_value=((1, 5), (1, 7)))
        low = Fraction(1, 9)
        bound = Mock(return_value=iter([(low, 1), (low, Fraction(5, 9)), (low, Fraction(1, 3))]))
        policy = Policies(rank_missing_peaks=rank, bound_partial_peaks=bound)
        self.assertIn("缩至 2/9", play(policy, "checkpoint-peakrank-flow")[0])
        axes, samples, target = bound.call_args.args
        rank.assert_called_once_with(axes, frozenset({(3, 7)}), 2)
        self.assertEqual(target, 2)
        self.assertEqual(tuple(samples), (((3, 7), 2), ((1, 5), 0), ((1, 7), 6)))

    def test_peakrank_rejects_input_order_for_equal_weights(self):
        rank = Mock(return_value=((3, 7), (1, 5)))
        with self.assertRaisesRegex(ValueError, "实际代表时刻"):
            play(Policies(rank_missing_peaks=rank), "checkpoint-peakrank-tie")

    def test_peakrange_flow_weights_recovered_samples(self):
        sizes = []
        missing = iter(((3, 3, 5, 7), (3, 3, 7, 7)))

        def gap(plan, seen):
            self.assertEqual(plan, ((1, 3), (3,), (5, 7), (7,)))
            sizes.append(len(tuple(seen)))
            return next(missing)

        p = Fraction(1, 3)
        bound = Mock(return_value=iter([(0, Fraction(5, 9)), (0, p), (Fraction(2, 9), p), (p, p)]))
        policy = Policies(find_receipt_gap=gap, bound_partial_peaks=bound)
        self.assertIn("收敛", play(policy, "checkpoint-peakrange-flow")[0])
        self.assertEqual(sizes, [2, 3])
        axes, rows, target = bound.call_args.args
        self.assertEqual(axes[0], ((1, 2), (3, 1)))
        self.assertEqual(target, 2)
        self.assertEqual(tuple(rows)[2:], (((3, 3, 5, 7), 2), ((3, 3, 7, 7), 2)))

    def test_peakrange_rejects_treating_none_as_missing(self):
        policy = Policies(bound_partial_peaks=Mock(return_value=iter([(0, 1), (0, Fraction(3, 4))])))
        with self.assertRaisesRegex(ValueError, "已知结果"):
            play(policy, "checkpoint-peakrange-none")

    def test_peakgrid_flow_rechecks_before_weighting(self):
        sizes = []
        missing = iter(((3, 3, 5, 7), (3, 3, 7, 7), None))

        def gap(axes, seen):
            self.assertEqual(axes, ((1, 3), (3,), (5, 7), (7,)))
            sizes.append(len(set(seen)))
            return next(missing)

        def weight(windows, samples):
            self.assertEqual(sizes, [2, 3, 4])
            self.assertEqual(sorted(dict(samples).values()), [0, 2, 2, 6])
            return {0: Fraction(4, 9), 2: Fraction(1, 3), 6: Fraction(2, 9)}

        policy = Policies(find_receipt_gap=gap, weight_receipt_peaks=weight)
        self.assertIn("1/3", play(policy, "checkpoint-peakgrid-flow")[0])

    def test_peakgrid_flow_stops_on_false_completeness(self):
        weight = Mock()
        policy = Policies(find_receipt_gap=Mock(return_value=None), weight_receipt_peaks=weight)
        with self.assertRaisesRegex(ValueError, "独立计划"):
            play(policy, "checkpoint-peakgrid-flow")
        weight.assert_not_called()

    def test_peakmass_flow_collects_actual_sample_times(self):
        ends = ((1, 3, 5, 7), (3, 3, 5, 7), (1, 3, 7, 7), (3, 3, 7, 7))

        def peaks(pauses, pages, observe):
            for times in ends:
                observe(pauses, ((*p[:2], t) for p, t in zip(pages, times)))
            return frozenset({0, 2, 6})

        measure = Mock(side_effect=[(4, 1, 0), (6, 2, 2), (6, 2, 6), (8, 2, 2)])
        weight = Mock(return_value={0: Fraction(4, 9), 2: Fraction(1, 3), 6: Fraction(2, 9)})
        policy = Policies(possible_receipt_peaks=peaks, measure_receipt_exposure=measure,
                          weight_receipt_peaks=weight)
        self.assertIn("2/9", play(policy, "checkpoint-peakmass-flow")[0])
        windows, samples = weight.call_args.args
        self.assertEqual(windows, ((1, 3), (3, 3), (5, 7), (7, 7)))
        self.assertEqual(tuple(samples), tuple(zip(ends, (0, 2, 6, 2))))

    def test_peakmass_rejects_normalizing_incomplete_samples(self):
        with self.assertRaisesRegex(ValueError, "重复和缺失"):
            play(Policies(weight_receipt_peaks=Mock(return_value={})), "checkpoint-peakmass-hole")

    def test_peakset_flow_requires_mixed_closure_times(self):
        measure = Mock()
        bound = Mock(return_value=((4, 8), (1, 2)))
        peaks = Mock(side_effect=[frozenset({0, 2}), frozenset({0, 2, 6})])
        policy = Policies(measure_receipt_exposure=measure, bound_receipt_exposure=bound,
                          possible_receipt_peaks=peaks)
        with self.assertRaisesRegex(ValueError, "时刻 6"):
            play(policy, "checkpoint-peakset-flow")
        self.assertIn("漏掉", play(policy, "checkpoint-peakset-flow")[0])
        pauses, pages, callback = peaks.call_args.args
        self.assertIs(callback, measure)
        self.assertEqual(bound.call_args.args[0], pauses)
        self.assertEqual(tuple(row[1:] for row in bound.call_args.args[1]), pages)

    def test_peakset_rejects_noncanonical_end(self):
        def peaks(pauses, pages, measure):
            return frozenset(measure(pauses, [("甲", 0, end)])[2] for end in (1, 8))

        with self.assertRaisesRegex(ValueError, "最早覆盖"):
            play(Policies(possible_receipt_peaks=peaks), "checkpoint-peakset-gap")

    def test_censor_flow_preserves_observations_and_reader_counter(self):
        measure = Mock()
        bound = Mock(return_value=((9, 11), (1, 2)))
        policy = Policies(measure_receipt_exposure=measure, bound_receipt_exposure=bound)
        self.assertIn("9 至 11", play(policy, "checkpoint-censor-flow")[0])
        pauses, rows, callback = bound.call_args.args
        self.assertEqual(pauses, ((0, 10),))
        self.assertEqual([r[3:] for r in rows if r[0] == 1], [(3, 8), (5, 9)])
        self.assertIs(callback, measure)

    def test_censor_clash_forbids_early_measurement(self):
        policy = Policies(bound_receipt_exposure=lambda pauses, rows, measure: measure(pauses, rows))
        with self.assertRaisesRegex(AssertionError, "不能调用"):
            play(policy, "checkpoint-censor-clash")
        reject = Policies(bound_receipt_exposure=Mock(side_effect=ValueError))
        self.assertIn("没有交集", play(reject, "checkpoint-censor-clash")[0])

    def test_exposure_flow_uses_both_pauses_and_earliest_peak(self):
        pauses = ((0, 5), (8, 12))
        lapses = Mock(return_value=pauses)
        measure = Mock(side_effect=[(7, 2, 8), (7, 2, 4)])
        policy = Policies(receipt_lapses=lapses, measure_receipt_exposure=measure)
        with self.assertRaisesRegex(ValueError, "较早"):
            play(policy, "checkpoint-exposure-flow")
        self.assertIn("首次为 4", play(policy, "checkpoint-exposure-flow")[0])
        self.assertEqual(lapses.call_args.args[1:], (3, 12))
        intervals, views = measure.call_args.args
        self.assertEqual(intervals, pauses)
        self.assertEqual(tuple(views), (("丙", 8, 11), ("甲", 3, 9), ("乙", 4, 8)))

    def test_exposure_tabs_rejects_page_totals(self):
        policy = Policies(measure_receipt_exposure=Mock(return_value=(13, 3, 4)))
        with self.assertRaisesRegex(ValueError, "只算一人"):
            play(policy, "checkpoint-exposure-tabs")

    def test_lapse_flow_uses_withdrawal_times_and_history(self):
        history = ((0, 0, 1), (2, 0, 0), (1, 0, 0), (0, 0, 0))
        replay = Mock(return_value=history)
        track = Mock()
        lapses = Mock(return_value=((0, 5), (8, 12)))
        policy = Policies(track_receipt_groups=track, replay_receipt_withdrawals=replay,
                          receipt_lapses=lapses)
        self.assertIn("[5, 8)", play(policy, "checkpoint-lapse-flow")[0])
        self.assertEqual(replay.call_args.args[1:], ((2, 0, 1), track))
        events, wait, end = lapses.call_args.args
        self.assertEqual(tuple(events), tuple(zip((0, 2, 8, 10), history)))
        self.assertEqual((wait, end), (3, 12))

    def test_lapse_boundary_rejects_adjacent_pauses(self):
        policy = Policies(receipt_lapses=Mock(return_value=((0, 5), (5, 9))))
        with self.assertRaisesRegex(ValueError, "展示时长"):
            play(policy, "checkpoint-lapse-boundary")

    def test_unlink_repeat_rejects_restoring_on_last_withdrawal(self):
        def replay(rows, drops, track):
            a, b, bridge = rows
            list(track(iter((b, bridge, a))))
            return ((0, 0, 1), (1, 1, 0), (0, 1, 0), (0, 1, 0))

        with self.assertRaisesRegex(ValueError, "首次撤回"):
            play(Policies(replay_receipt_withdrawals=replay), "checkpoint-unlink-repeat")

    def test_unlink_flow_keeps_equal_responses_distinct(self):
        track = Mock()
        replay = Mock(return_value=((0, 0, 1), (0, 0, 1), (1, 1, 0), (1, 0, 0), (0, 0, 0)))
        policy = Policies(track_receipt_groups=track, replay_receipt_withdrawals=replay)
        self.assertIn("第二条撤回", play(policy, "checkpoint-unlink-flow")[0])
        rows, drops, callback = replay.call_args.args
        self.assertEqual(rows[2:], ((True, {"a", "b"}),) * 2)
        self.assertEqual(drops, (2, 3, 1, 0))
        self.assertIs(callback, track)

    def test_cluster_flow_preserves_unverified_response_position(self):
        sources = (frozenset({"left", "a"}), frozenset({"right", "b"}), None,
                   frozenset({"both", "a", "b"}))
        check = Mock(side_effect=sources)

        def track(rows):
            self.assertEqual(tuple(rows), tuple(zip((True, False, True, True), sources)))
            return iter(((1, 0, 0), (1, 1, 0), (1, 1, 0), (0, 0, 1)))

        policy = Policies(check_receipt_lineage=check, track_receipt_groups=track)
        self.assertIn("冲突组", play(policy, "checkpoint-cluster-flow")[0])
        self.assertEqual([c.args[0] for c in check.call_args_list], ["left", "right", "bad", "both"])
        self.assertEqual(check.call_args.args[2]("bad"), ("a", "b", "bad"))

    def test_cluster_bridge_rejects_stale_votes(self):
        track = Mock(return_value=iter(((1, 0, 0), (2, 0, 0), (2, 0, 0), (0, 0, 1))))
        with self.assertRaisesRegex(ValueError, "合并"):
            play(Policies(track_receipt_groups=track), "checkpoint-cluster-bridge")

    def test_lineage_detects_reroute_after_planning(self):
        choose = Mock(return_value=(3, "b", "a"))
        allowed = frozenset({"mirror", "d"})
        check = Mock(side_effect=[allowed, None])
        policy = Policies(choose_receipt_referee=choose, check_receipt_lineage=check)
        self.assertIn("保留两个假设", play(policy, "checkpoint-lineage-flow")[0])
        self.assertEqual(tuple(choose.call_args.args[3]), ((3, 2, allowed),))
        self.assertEqual(check.call_count, 2)
        for call, source in zip(check.call_args_list, ((), ("c",))):
            root, approved, parents = call.args
            self.assertEqual((root, approved, parents(root), parents("d")),
                             ("mirror", allowed, ("d",), source))

    def test_lineage_rejects_cycle_after_shared_source(self):
        check = Mock(return_value=frozenset({"r", "a", "b", "s"}))
        with self.assertRaisesRegex(ValueError, "循环引用"):
            play(Policies(check_receipt_lineage=check), "checkpoint-lineage-cycle")

    def test_dispute_flow_passes_candidates_and_all_offers(self):
        find = Mock(return_value=(("a", 3), ("b", 2)))
        choose = Mock(return_value=(3, "b", "a"))
        policy = Policies(find_receipt_suspects=find, choose_receipt_referee=choose)
        self.assertIn("复查 b", play(policy, "checkpoint-dispute-flow")[0])
        state, rows, pair, offers = choose.call_args.args
        self.assertEqual((state, rows), (find.call_args.args[0], tuple(find.call_args.args[1])))
        self.assertEqual(pair, ("a", "b"))
        self.assertEqual(tuple(offers), ((2, 0, {"mirror", "c"}), (5, 1, {"d"}),
                                         (3, 2, {"d"}), (4, 3, {"e"})))

    def test_dispute_rejects_shared_archive(self):
        policy = Policies(choose_receipt_referee=Mock(return_value=(2, "b", "a")))
        with self.assertRaisesRegex(ValueError, "镜像"):
            play(policy, "checkpoint-dispute-source")

    def test_suspect_flow_replays_each_hypothesis_separately(self):
        find = Mock(return_value=(("a", 3), ("b", 2)))
        seen = []

        def replay(state, queries, budget, offline, readings, count):
            self.assertEqual((state, budget), ((False, (0, 9)), 1))
            self.assertEqual(queries, ((2, "a"), (4, "b"), (7, "c")))
            seen.append((offline, tuple(readings), count))
            return True

        policy = Policies(find_receipt_suspects=find, replay_receipt_outage=replay)
        self.assertIn("独立证据", play(policy, "checkpoint-suspect-flow")[0])
        self.assertEqual(seen, [({"a"}, ((4, 4), (7, 6)), 3), ({"b"}, ((2, 1), (7, 6)), 2)])

    def test_suspect_group_distinguishes_no_candidates_from_consistency(self):
        find = Mock(side_effect=[(("a", 3),), None])
        with self.assertRaisesRegex(ValueError, "不能恢复一致"):
            play(Policies(find_receipt_suspects=find), "checkpoint-suspect-group")

    def test_outage_replay_compares_two_readings_with_same_bound(self):
        bound = Mock(return_value=7)
        replay = Mock(side_effect=[True, False])
        policy = Policies(bound_receipt_outages=bound, replay_receipt_outage=replay)
        self.assertIn("仅支持两种", play(policy, "checkpoint-outage-flow")[0])
        bound.assert_called_once()
        self.assertEqual(replay.call_count, 2)
        for call, count in zip(replay.call_args_list, (2, 1)):
            self.assertEqual(call.args[:3], bound.call_args.args)
            self.assertEqual(call.args[3], {"b"})
            self.assertEqual(tuple(call.args[4]), ((9, 8), (2, count)))
            self.assertEqual(call.args[5], 7)

    def test_outage_duplicate_cannot_replace_missing_reading(self):
        policy = Policies(replay_receipt_outage=Mock(return_value=True))
        with self.assertRaisesRegex(ValueError, "重复响应"):
            play(policy, "checkpoint-outage-duplicate")

    def test_dropcut_flow_compares_archive_placements(self):
        plan = Mock(return_value=(4, 6))
        bound = Mock(side_effect=[2, 6, 4])
        policy = Policies(plan_receipt_samples=plan, bound_receipt_outages=bound)
        self.assertIn("最多剩四种", play(policy, "checkpoint-dropcut-flow")[0])
        state = (True, (2, 6))
        plan.assert_called_once_with(state, (3, 4, 5, 6, 7), 2)
        shared = ((4, "a"), (6, "a"))
        self.assertEqual([c.args for c in bound.call_args_list],
                         [(state, shared, 0), (state, shared, 1), (state, ((4, "a"), (6, "b")), 1)])

    def test_dropcut_tail_rejects_independent_query_losses(self):
        policy = Policies(bound_receipt_outages=Mock(side_effect=[2, 2]))
        with self.assertRaisesRegex(ValueError, "一起丢失"):
            play(policy, "checkpoint-dropcut-tail")

    def test_batchcut_flow_reaudits_selected_samples(self):
        audit = Mock(side_effect=[(True, (2, 6)), (False, (4, 5))])
        plan = Mock(return_value=(4, 6))
        policy = Policies(audit_receipt_steps=audit, plan_receipt_samples=plan)
        self.assertIn("下标 4 或 5", play(policy, "checkpoint-batchcut-flow")[0])
        plan.assert_called_once_with((True, (2, 6)), (3, 4, 5, 6, 7), 2)
        self.assertEqual([(c.args[0], tuple(c.args[1])) for c in audit.call_args_list],
                         [((0, 6), ((2, 2),)), ((0, 6), ((2, 2), (4, 4), (6, 5)))])

    def test_batchcut_rejects_unsplittable_group(self):
        plan = Mock(side_effect=[(3, 7), (3, 8)])
        with self.assertRaisesRegex(ValueError, "无法再细分"):
            play(Policies(plan_receipt_samples=plan), "checkpoint-batchcut-sparse")

    def test_tally_flow_keeps_log_loss_until_next_sample(self):
        locate = Mock(return_value=("right", 1, 2))
        audit = Mock(side_effect=[(True, (2, 2)), (False, (2, 2))])
        policy = Policies(locate_receipt_omission=locate, audit_receipt_steps=audit)
        self.assertIn("第二次读取", play(policy, "checkpoint-tally-flow")[0])
        locate.assert_called_once_with(("查", "读", "读", "判"), ("查", "读", "判"))
        self.assertEqual([(c.args[0], tuple(c.args[1])) for c in audit.call_args_list],
                         [((1, 2), ((2, 2),)), ((1, 2), ((2, 2), (3, 2)))])

    def test_tally_clash_rejects_log_loss(self):
        audit = Mock(side_effect=[(True, None), (False, None)])
        policy = Policies(audit_receipt_steps=audit)
        with self.assertRaisesRegex(ValueError, "都不成立"):
            play(policy, "checkpoint-tally-clash")
        self.assertIn("矛盾", play(policy, "checkpoint-tally-clash")[0])

    def test_omit_rejects_false_certainty_and_incompatible_logs(self):
        for answers in ([("left", 2, 2)], [("left", 1, 2), ("left", 2, 2)]):
            policy = Policies(locate_receipt_omission=Mock(side_effect=answers))
            with self.assertRaises(ValueError):
                play(policy, "checkpoint-omit-repeat")

    def test_omit_flow_uses_logs_of_selected_pair(self):
        a, b, c = (4, 1, ("gap", 0)), (4, 2, ("gap", 0)), (4, 5, ("verified", None))
        trace = Mock(return_value=(a, c))
        locate = Mock(return_value=("right", 2, 2))
        policy = Policies(trace_receipt_conflict=trace, locate_receipt_omission=locate)
        self.assertIn("仍需另查", play(policy, "checkpoint-omit-flow")[0])
        self.assertEqual(tuple(trace.call_args.args[0]), (b, c, a))
        locate.assert_called_once_with(("查", "读", "校验", "判"), ("查", "读", "判"))

    def test_origin_split_rejects_agreeing_pair(self):
        a, b = (4, 1, ("gap", 0)), (4, 2, ("gap", 0))
        c, d = (4, 5, ("gap", 1)), (4, 9, ("verified", None))
        trace = Mock(side_effect=[(a, d), (b, c), (a, b)])
        with self.assertRaisesRegex(ValueError, "跨越"):
            play(Policies(trace_receipt_conflict=trace), "checkpoint-origin-split")
        self.assertEqual(tuple(trace.call_args.args[0]), (b, c, a, d, b, c))

    def test_origin_flow_replays_only_selected_records(self):
        a, c = (4, 1, ("gap", 0)), (4, 5, ("gap", 1))
        fresh = (6, 12, ("unknown", 1))
        trace = Mock(side_effect=[(a, c), (fresh,)])
        join = Mock(side_effect=[(4, a[2]), (4, ("conflict", None)), (6, fresh[2])])
        policy = Policies(trace_receipt_conflict=trace, join_receipt_reviews=join)
        self.assertIn("记录 12", play(policy, "checkpoint-origin-flow")[0])
        self.assertEqual([call.args for call in join.call_args_list],
                         [(None, (4, a[2])), ((4, a[2]), (4, c[2])), (None, (6, fresh[2]))])

    def test_join_replay_checks_both_groupings(self):
        conflict = (4, ("conflict", None))
        join = Mock(side_effect=[conflict, conflict, conflict, (4, ("verified", None))])
        with self.assertRaisesRegex(ValueError, "分组"):
            play(Policies(join_receipt_reviews=join), "checkpoint-join-replay")
        self.assertEqual(join.call_count, 4)

    def test_join_flow_preserves_newer_unknown(self):
        old, latest = (2, ("verified", None)), (4, ("unknown", 1))
        stable = Mock(side_effect=[old, None, latest])
        join = Mock(side_effect=[latest] * 4)
        policy = Policies(read_stable_receipt=stable, join_receipt_reviews=join)
        self.assertIn("迟到", play(policy, "checkpoint-join-flow")[0])
        self.assertEqual([call.args for call in join.call_args_list],
                         [(latest, None), (latest, old), (None, latest), (old, latest)])
        self.assertEqual([(n, stamp(), review()) for n, stamp, review in
                          (call.args for call in stable.call_args_list)],
                         [(1, 2, old[1]), (1, 3, ("gap", 0)), (1, 4, latest[1])])

    def test_stamp_flow_rejects_mixed_evidence(self):
        def verify(limit, ids, probe):
            self.assertEqual((limit, ids), (1, (8,)))
            if not probe(8, 0):
                return "gap", 0
            self.assertTrue(probe(8, 1))
            return "verified", None

        def replay(attempts, stamp, review):
            self.assertEqual(attempts, 2)
            self.assertEqual((stamp(), review(), stamp()), (2, ("verified", None), 4))
            self.assertEqual((stamp(), review(), stamp()), (4, ("gap", 0), 4))
            return 4, ("gap", 0)

        policy = Policies(verify_receipt_explanation=verify, read_stable_receipt=replay)
        self.assertIn("重新核验", play(policy, "checkpoint-stamp-flow")[0])
        mixed = Policies(verify_receipt_explanation=verify,
                         read_stable_receipt=lambda n, stamp, review: (stamp(), review()))
        with self.assertRaisesRegex(ValueError, "跨版本"):
            play(mixed, "checkpoint-stamp-flow")

    def test_stamp_busy_disallows_review(self):
        def observe(n, stamp, review):
            self.assertEqual((n, stamp(), stamp()), (2, 3, 3))

        self.assertIn("预算用尽", play(Policies(read_stable_receipt=observe), "checkpoint-stamp-busy")[0])
        with self.assertRaisesRegex(ValueError, "写入期间"):
            play(Policies(read_stable_receipt=lambda n, stamp, review: review()), "checkpoint-stamp-busy")

    def test_proof_replays_original_citations_after_record_loss(self):
        def verify(limit, ids, probe):
            self.assertEqual((limit, ids), (2, (3, 8)))
            self.assertIsNone(probe(3, 1))
            self.assertTrue(probe(8, 1))
            return ("verified", None) if probe(8, 2) else ("unknown", 2)

        explain = Mock(return_value=(3, 8))
        policy = Policies(explain_receipt_precision=explain, verify_receipt_explanation=verify)
        self.assertIn("无法核实", play(policy, "checkpoint-proof-flow")[0])
        explain.assert_called_once()
        self.assertEqual(dict(explain.call_args.args[1]), {3: {0, 1}, 8: {1, 2}, 9: {2}})

    def test_proof_rejects_premature_unknown(self):
        policy = Policies(verify_receipt_explanation=Mock(side_effect=[("unknown", 0), ("gap", 1)]))
        with self.assertRaisesRegex(ValueError, "缺口"):
            play(policy, "checkpoint-proof-gap")
        self.assertIn("不能据此", play(policy, "checkpoint-proof-gap")[0])

    def test_explanation_follows_rendered_precision_limits(self):
        def select(values, rules, limit, render):
            for digits in range(limit + 1):
                shown = render(values, digits)
                if rules[0][2] < Fraction(shown[0]) < rules[1][2]:
                    return digits, shown
            return None

        def explain(limit, rows):
            self.assertEqual(tuple(rows), ((1, frozenset({0, 2})), (2, frozenset({1}))))
            return (1, 2) if limit == 2 else None

        policy = Policies(select_receipt_precision=select, explain_receipt_precision=Mock(side_effect=explain))
        self.assertIn("允许三位", play(policy, "checkpoint-explain-flow")[0])
        self.assertEqual([c.args[0] for c in policy.explain_receipt_precision.call_args_list], [2, 3])

    def test_explanation_rejects_nonminimal_cover(self):
        explain = Mock(side_effect=[(1, 3, 8), (3, 8)])
        policy = Policies(explain_receipt_precision=explain)
        with self.assertRaisesRegex(ValueError, "额外引用"):
            play(policy, "checkpoint-explain-greedy")
        self.assertIn("可以省略", play(policy, "checkpoint-explain-greedy")[0])

    def test_precision_flow_uses_original_values_at_every_precision(self):
        samples = (("0", "-1", "1"), ("0.4", "-1.0", "1.4"),
                   ("0.44", "-0.95", "1.39"), ("0.444", "-0.945", "1.389"))
        render = Mock(side_effect=samples)

        def select(values, rules, limit, display):
            self.assertEqual(values, (Fraction(4, 9), Fraction(-17, 18), Fraction(25, 18)))
            self.assertEqual(rules, ((0, ">", Fraction("0.44")), (1, "<", Fraction("-0.94"))))
            for digits in range(3):
                self.assertEqual(display(values, digits), samples[digits])
            if limit == 2:
                return None
            self.assertEqual(limit, 6)
            return 3, display(values, 3)

        policy = Policies(select_receipt_precision=select, round_receipt_effects=render)
        self.assertIn("不足", play(policy, "checkpoint-precision-limit")[0])
        render.assert_not_called()
        self.assertIn("0.444", play(policy, "checkpoint-precision-flow")[0])
        self.assertEqual([c.args[1] for c in render.call_args_list], [0, 1, 2, 3])
        for digits, row in enumerate(samples):
            total, metric, weight = map(Fraction, row)
            self.assertEqual(total, metric + weight)
            self.assertEqual(total > Fraction("0.44") and metric < Fraction("-0.94"), digits == 3)

    def test_precision_rejects_using_last_available_but_misleading_display(self):
        def fallback(values, rules, limit, render):
            rows = [render(values, digits) for digits in range(limit + 1)]
            return limit, rows[-1]

        with self.assertRaisesRegex(ValueError, "严格大于"):
            play(Policies(select_receipt_precision=fallback), "checkpoint-precision-limit")

    def test_round_flow_uses_exact_decomposition(self):
        f = Fraction
        values = (f(4, 9), f(-17, 18), f(25, 18))

        def decompose(old, new, mix):
            mix(old)
            mix((("快", 4, new[1][2]), ("慢", 1, new[0][2])))
            mix((("快", 1, old[0][2]), ("慢", 4, old[1][2])))
            mix(tuple(reversed(new)))
            return values

        render = Mock(side_effect=[("1.00", "0.34", "0.33", "0.33"), ("0.44", "-0.95", "1.39")])
        policy = Policies(decompose_receipt_delay=Mock(side_effect=decompose), round_receipt_effects=render)
        self.assertIn("合计 1.00", play(policy, "checkpoint-round-tie")[0])
        policy.decompose_receipt_delay.assert_not_called()
        self.assertIn("指标贡献 -0.95", play(policy, "checkpoint-round-flow")[0])
        render.assert_called_with(values, 2)
        candidates = [(-95, 139), (-94, 138)]
        errors = [abs(f(a, 100) - values[1]) + abs(f(b, 100) - values[2]) for a, b in candidates]
        self.assertLess(errors[0], errors[1])

    def test_round_tie_rejects_balanced_but_unstable_order(self):
        render = Mock(return_value=("1.00", "0.33", "0.33", "0.34"))
        with self.assertRaisesRegex(ValueError, "输入顺序"):
            play(Policies(round_receipt_effects=render), "checkpoint-round-tie")

    def test_decompose_flow_reweights_detected_samples_by_name(self):
        f = Fraction

        def mix(rows):
            data = tuple(rows)
            weights = [w * metrics[1] for _, w, metrics in data]
            delay = sum(w * row[2][3] for w, row in zip(weights, data, strict=True)) / sum(weights)
            return (None, None, None, delay, None), ()

        def decompose(old, new, combine):
            self.assertEqual([x[0] for x in old], ["快", "慢"])
            self.assertEqual([x[0] for x in new], ["慢", "快"])
            delays = []
            for weights, metrics in ((old, old), (old, new), (new, old), (new, new)):
                w = {name: weight for name, weight, _ in weights}
                m = {name: values for name, _, values in metrics}
                rows = tuple((name, w[name], m[name]) for name in ("快", "慢"))
                delays.append(combine(rows)[0][3])
            self.assertEqual(delays, [f(7, 3), f(5, 3), f(4), f(25, 9)])
            return f(4, 9), f(-17, 18), f(25, 18)

        policy = Policies(decompose_receipt_delay=decompose, mix_receipt_shifts=Mock(side_effect=mix))
        self.assertIn("增加 4/9", play(policy, "checkpoint-decompose-reversal")[0])
        policy.mix_receipt_shifts.assert_not_called()
        self.assertIn("25/18", play(policy, "checkpoint-decompose-flow")[0])
        self.assertEqual(policy.mix_receipt_shifts.call_count, 4)

    def test_decompose_rejects_positional_alignment(self):
        def wrong(old, new, mix):
            mix(old)
            mix(tuple((x[0], x[1], y[2]) for x, y in zip(old, new, strict=True)))

        with self.assertRaisesRegex(ValueError, "场景名"):
            play(Policies(decompose_receipt_delay=wrong), "checkpoint-decompose-reversal")

    def test_mixture_flow_matches_joint_distribution_of_replay_paths(self):
        from itertools import product
        from math import prod

        f = Fraction
        early = (f(0), f(111, 256), f(145, 256), f(79, 37), f(37, 8))
        late = (f(1, 8), f(27, 128), f(85, 128), f(2), f(19, 4))
        evaluate = Mock(side_effect=[early, late])

        def mix(rows):
            self.assertEqual(tuple(rows), (("第3次", 1, early), ("第4次", 1, late)))
            hits = {3: f(0), 4: f(0)}
            false = cost = delay = f(0)
            for change in hits:
                rates = [f(1, 2) if i < change else f(3, 4) for i in range(1, 6)]
                for bits in product((0, 1), repeat=5):
                    mass = prod(p if bit else 1 - p for p, bit in zip(rates, bits, strict=True)) / 2
                    stop = 3 if all(bits[:3]) else 5 if sum(bits) >= 4 else None
                    cost += mass * (stop or 5)
                    if stop is None:
                        continue
                    if stop < change:
                        false += mass
                    else:
                        hits[change] += mass
                        delay += mass * (stop - change + 1)
            total = sum(hits.values())
            return ((false, total, 1 - false - total, delay / total, cost),
                    (("第3次", hits[3] / total), ("第4次", hits[4] / total)))

        policy = Policies(mix_receipt_shifts=mix, evaluate_receipt_shift=evaluate)
        self.assertIn("37/55", play(policy, "checkpoint-mixture-delay")[0])
        evaluate.assert_not_called()
        self.assertIn("23/11", play(policy, "checkpoint-mixture-flow")[0])
        self.assertEqual([call.args[2] for call in evaluate.call_args_list], [3, 4])

    def test_mixture_rejects_reusing_prior_weights_after_detection(self):
        mix = Mock(return_value=((), (("第3次", Fraction(1, 2)), ("第4次", Fraction(1, 2)))))
        with self.assertRaisesRegex(ValueError, "场景占比"):
            play(Policies(mix_receipt_shifts=mix), "checkpoint-mixture-delay")

    def test_shift_flow_enumerates_paths_with_two_change_times(self):
        from itertools import product
        from math import prod

        f = Fraction
        calibrate = Mock(return_value=((2, 3, f(0)), (3, 3, f(1, 8)), (5, 4, f(7, 32))))

        def evaluate(before, after, change, looks):
            self.assertEqual(looks, ((2, 3), (3, 3), (5, 4)))
            rates = [before if i < change else after for i in range(1, 6)]
            at_three = at_five = f(0)
            for bits in product((0, 1), repeat=5):
                mass = prod(p if bit else 1 - p for p, bit in zip(rates, bits, strict=True))
                if all(bits[:3]):
                    at_three += mass
                elif sum(bits) >= 4:
                    at_five += mass
            false = at_three if change == 4 else f(0)
            detected = at_three + at_five - false
            delay = ((at_three - false) + (6 - change) * at_five) / detected
            return false, detected, 1 - false - detected, delay, 5 - 2 * at_three

        policy = Policies(calibrate_receipt_stops=calibrate, evaluate_receipt_shift=evaluate)
        self.assertIn("平均延迟 2 次", play(policy, "checkpoint-shift-delay")[0])
        calibrate.assert_not_called()
        self.assertIn("19/4", play(policy, "checkpoint-shift-flow")[0])
        calibrate.assert_called_once_with(f(1, 2), ((2, f(1, 8)), (3, f(1, 4)), (5, f(1, 4))))

    def test_shift_rejects_including_false_alerts_in_detection(self):
        f = Fraction
        evaluate = Mock(side_effect=[(0, f(111, 256), f(145, 256), f(79, 37), f(37, 8)),
                                     (0, f(43, 128), f(85, 128), 2, f(19, 4))])
        with self.assertRaisesRegex(ValueError, "提前误报"):
            play(Policies(evaluate_receipt_shift=evaluate), "checkpoint-shift-delay")

    def test_calibration_checks_each_prefix_and_lower_threshold(self):
        from itertools import product

        plan = ((2, 3, Fraction(0)), (3, 3, Fraction(1, 8)), (5, 4, Fraction(7, 32)))
        calibrate = Mock(return_value=plan)
        checks = []

        def audit(risk, budget, looks):
            self.assertEqual(risk, Fraction(1, 2))
            n = looks[-1][0]
            checks.append((looks, budget))
            hits = [0] * len(looks)
            for path in product((0, 1), repeat=n):
                for index, (at, threshold) in enumerate(looks):
                    if sum(path[:at]) >= threshold:
                        hits[index] += 1
                        break
            first = tuple(Fraction(hit, 2**n) for hit in hits)
            return first, sum(first), sum(first) <= budget

        policy = Policies(calibrate_receipt_stops=calibrate, audit_receipt_stops=audit)
        self.assertIn("新增 3/32", play(policy, "checkpoint-calibrate-carry")[0])
        self.assertFalse(checks)
        self.assertIn("累计 7/32", play(policy, "checkpoint-calibrate-flow")[0])
        self.assertEqual([looks[-1] for looks, _ in checks],
                         [(2, 3), (2, 2), (3, 3), (3, 2), (5, 4), (5, 3)])
        self.assertEqual([budget for _, budget in checks], [Fraction(1, 8)] * 2 + [Fraction(1, 4)] * 4)

    def test_calibration_rejects_skipping_final_look_with_unused_budget(self):
        plan = ((2, 3, Fraction(0)), (3, 3, Fraction(1, 8)), (5, 6, Fraction(1, 8)))
        policy = Policies(calibrate_receipt_stops=Mock(return_value=plan))
        with self.assertRaisesRegex(ValueError, "最小门槛"):
            play(policy, "checkpoint-calibrate-carry")

    def test_stops_flow_derives_fixed_thresholds_and_counts_first_hits(self):
        from itertools import product

        def test(capacity, risk, alpha, plan, sample):
            self.assertEqual((capacity, risk, alpha), (9, Fraction(1, 2), Fraction(1, 4)))
            values = dict(sample)
            self.assertEqual(tuple(values), plan)
            k = sum(v > capacity for v in values.values())
            tails = sum(sum(bits) >= k for bits in product((0, 1), repeat=len(plan)))
            p = Fraction(tails, 2**len(plan))
            return k, p, p <= alpha

        def audit(risk, alpha, looks):
            self.assertEqual(looks, ((2, 2), (5, 4)))
            paths = tuple(product((0, 1), repeat=5))
            first = sum(sum(bits[:2]) == 2 for bits in paths)
            second = sum(sum(bits[:2]) < 2 and sum(bits) >= 4 for bits in paths)
            total = Fraction(first + second, 32)
            return (Fraction(first, 32), Fraction(second, 32)), total, total <= alpha

        policy = Policies(test_receipt_risk=Mock(side_effect=test), audit_receipt_stops=audit)
        self.assertIn("5/16", play(policy, "checkpoint-stops-overlap")[0])
        policy.test_receipt_risk.assert_not_called()
        self.assertIn("超出预算", play(policy, "checkpoint-stops-flow")[0])
        self.assertEqual(policy.test_receipt_risk.call_count, 8)

    def test_stops_rejects_sum_of_overlapping_tails(self):
        audit = Mock(return_value=((Fraction(1, 4), Fraction(3, 16)), Fraction(7, 16), False))
        with self.assertRaisesRegex(ValueError, "先前未告警"):
            play(Policies(audit_receipt_stops=audit), "checkpoint-stops-overlap")

    def test_binomial_flow_uses_model_risk_and_fixed_sample(self):
        from itertools import product

        size = Mock(return_value=(9, Fraction(1, 15), Fraction(3, 5)))

        def assess(capacity, risk, alpha, plan, observations):
            self.assertEqual((capacity, risk, alpha), (9, Fraction(1, 15), Fraction(1, 20)))
            self.assertEqual(plan, (1, 2, 3, 4, 5))
            data = tuple(observations)
            self.assertEqual(data.count((2, 10)), 2)
            if len(data) == 5:
                self.assertNotIn(5, dict(data))
                return None
            self.assertEqual(dict(data), {1: 8, 2: 10, 3: 9, 4: 8, 5: 10})
            tail = sum(risk**sum(bits) * (1 - risk)**(5 - sum(bits))
                       for bits in product((0, 1), repeat=5) if sum(bits) >= 2)
            return 2, tail, tail <= alpha

        policy = Policies(size_receipt_capacity=size, test_receipt_risk=assess)
        self.assertIn("2 次超限", play(policy, "checkpoint-binomial-late")[0])
        size.assert_not_called()
        self.assertIn("拒绝", play(policy, "checkpoint-binomial-flow")[0])
        size.assert_called_once_with(((8, 336), (9, 448), (10, 56)), 1, Fraction(1, 10))

    def test_binomial_rejects_premature_verdict(self):
        early = Mock(return_value=(2, Fraction(29471, 759375), True))
        with self.assertRaisesRegex(ValueError, "重投"):
            play(Policies(test_receipt_risk=early), "checkpoint-binomial-late")

    def test_capacity_scenarios_check_risk_under_two_weight_models(self):
        from itertools import product

        histogram = ((8, 336), (9, 448), (10, 56))
        count = Mock(return_value=histogram)

        def size(data, ratio, limit):
            self.assertEqual((data, limit), (histogram, Fraction(1, 10)))
            risks = []
            for capacity in (8, 9, 10):
                tails = []
                for weights in product((1, ratio), repeat=3):
                    masses = [(x, n * w) for (x, n), w in zip(data, weights, strict=True)]
                    tails.append(Fraction(sum(m for x, m in masses if x > capacity),
                                          sum(m for _, m in masses)))
                risks.append(max(tails))
            index = 1 if ratio == 1 else 2
            self.assertLessEqual(risks[index], limit)
            self.assertGreater(risks[index - 1], limit)
            return 8 + index, risks[index], risks[index - 1]

        policy = Policies(count_receipt_layouts=count, size_receipt_capacity=size)
        self.assertIn("等权", play(policy, "checkpoint-capacity-skew")[0])
        count.assert_not_called()
        self.assertIn("3/17", play(policy, "checkpoint-capacity-flow")[0])
        count.assert_called_once()

    def test_capacity_rejects_missing_normalization(self):
        size = Mock(side_effect=[(9, Fraction(1, 15), Fraction(3, 5)), (10, 0, Fraction(3, 15))])
        with self.assertRaisesRegex(ValueError, "归一化"):
            play(Policies(size_receipt_capacity=size), "checkpoint-capacity-skew")

    def test_count_flow_matches_exhaustive_four_bit_histogram(self):
        from collections import Counter
        from itertools import combinations

        def count(width, moves, counts):
            self.assertEqual(width, 4)
            self.assertEqual([move[3] for move in moves], ["0", "10"])
            histogram = Counter()
            for keys in combinations(range(16), 11):
                if all(sum(format(k, "04b").startswith(p) for k in keys) == n
                       for _, p, n in counts):
                    histogram[sum(k < 12 for k in keys)] += 1
            self.assertEqual(sum(histogram.values()), 840)
            return tuple(sorted(histogram.items()))

        build = Mock(return_value=((5, 0, 6), (5, 8, 11), (5, 12, 13), (5, 14, 15)))
        policy = Policies(count_receipt_layouts=count, build_receipt_layout=build)
        self.assertIn("448 种", play(policy, "checkpoint-count-flow")[0])
        self.assertEqual(build.call_args.args[-1], 9)

    def test_count_rejects_missing_cross_batch_choices(self):
        count = Mock(side_effect=[((0, 4), (1, 4), (2, 4)), ((0, 4), (1, 8), (2, 4))])
        policy = Policies(count_receipt_layouts=count)
        with self.assertRaisesRegex(ValueError, "跨批分配"):
            play(policy, "checkpoint-count-batches")
        self.assertIn("16 种", play(policy, "checkpoint-count-batches")[0])

    def test_construct_flow_uses_first_feasible_key_sequence(self):
        from itertools import combinations, groupby

        keys = next(keys for keys in combinations(range(16), 11)
                    if sum(k < 8 for k in keys) == 6
                    and sum(12 <= k < 14 for k in keys) == 1
                    and sum(k < 12 for k in keys) == 9)
        layout = []
        for _, group in groupby(enumerate(keys), key=lambda pair: pair[1] - pair[0]):
            run = [key for _, key in group]
            layout.append((5, run[0], run[-1] + 1))
        build = Mock(return_value=tuple(layout))
        verify = Mock(return_value=True)
        policy = Policies(build_receipt_layout=build, verify_receipt_layout=verify)
        self.assertIn("四段", play(policy, "checkpoint-construct-flow")[0])
        self.assertEqual(verify.call_args.args[:4], build.call_args.args)
        self.assertEqual(tuple(verify.call_args.args[4]), tuple(layout))

    def test_construct_rejects_valid_but_later_keys(self):
        build = Mock(return_value=((5, 1, 7), (5, 8, 11), (5, 12, 13), (5, 14, 15)))
        policy = Policies(build_receipt_layout=build, verify_receipt_layout=Mock(return_value=True))
        with self.assertRaisesRegex(ValueError, "最小占用键"):
            play(policy, "checkpoint-construct-flow")

    def test_construct_order_reserves_move_for_second_batch(self):
        build = Mock(return_value=((1, 0, 1), (2, 2, 3)))
        self.assertIn("第二批选键 2", play(Policies(build_receipt_layout=build),
                                           "checkpoint-construct-order")[0])

    def test_layout_samples_match_totals_but_differ_inside_prefix(self):
        bound = Mock(return_value=(8, 10))
        observed = []

        def verify(width, moves, counts, target, layout):
            self.assertEqual(width, 4)
            keys = [key for batch, start, stop in layout for key in range(start, stop)]
            self.assertEqual(len(set(keys)), 11)
            self.assertEqual(sum(key < 8 for key in keys), 6)
            self.assertEqual(sum(key < 12 for key in keys), target)
            nested = sum(key in (12, 13) for key in keys)
            observed.append((target, nested))
            return nested == 1

        policy = Policies(bound_receipt_moves=bound, verify_receipt_layout=verify)
        self.assertIn("8 张", play(policy, "checkpoint-layout-forged")[0])
        bound.assert_not_called()
        self.assertEqual(observed, [(8, 2), (8, 1), (10, 1)])
        observed.clear()
        self.assertIn("10 张", play(policy, "checkpoint-layout-flow")[0])
        bound.assert_called_once()
        self.assertEqual(observed, [(8, 1), (10, 1)])

    def test_layout_rejects_acceptance_by_total_alone(self):
        policy = Policies(verify_receipt_layout=Mock(return_value=True))
        with self.assertRaisesRegex(ValueError, "前缀 110"):
            play(policy, "checkpoint-layout-forged")

    def test_volume_bounds_match_all_four_bit_occupancies(self):
        moves = ((5, 1, 2, "0", 8), (5, 2, 1, "10", 4))
        diff = Mock(return_value=moves)

        def bound(width, plan, counts):
            self.assertEqual((width, plan), (4, moves))
            masks = [(sum(1 << k for k in range(16) if format(k, "04b").startswith(prefix)), n)
                     for _, prefix, n in counts]
            possible = [(bits & 0x0fff).bit_count() for bits in range(1 << 16)
                        if all((bits & mask).bit_count() == n for mask, n in masks)]
            return min(possible), max(possible)

        policy = Policies(diff_receipt_routes=diff, bound_receipt_moves=bound)
        self.assertIn("9 张", play(policy, "checkpoint-volume-tighten")[0])
        diff.assert_not_called()
        self.assertIn("8 至 10", play(policy, "checkpoint-volume-flow")[0])
        diff.assert_called_once()

    def test_volume_rejects_uniform_estimate(self):
        policy = Policies(bound_receipt_moves=Mock(return_value=(8, 9)))
        with self.assertRaisesRegex(ValueError, "未迁移容量"):
            play(policy, "checkpoint-volume-tighten")

    def test_route_diff_compares_rules_even_with_identical_shard_sets(self):
        validated = []

        def validate(batches, width, routes):
            self.assertEqual((batches, width), ((5,), 4))
            validated.append(tuple(routes))
            return {5: frozenset({1, 2})}

        def diff(width, old, new):
            self.assertEqual(width, 4)
            self.assertEqual([tuple(old), tuple(new)], validated)
            self.assertEqual([len(rules) for rules in validated], [2, 4])
            return (5, 1, 2, "0", 8), (5, 2, 1, "10", 4)

        policy = Policies(validate_receipt_routes=validate, diff_receipt_routes=diff)
        self.assertIn("12 个", play(policy, "checkpoint-route-diff-flow")[0])
        for key in range(16):
            bits = format(key, "04b")
            owners = [[s for _, s, p in rules if bits.startswith(p)] for rules in validated]
            expected = [[1], [2]] if key < 8 else [[2], [1 if key < 12 else 2]]
            self.assertEqual(owners, expected)

    def test_route_diff_rejects_rewriting_unchanged_keys(self):
        diff = Mock(return_value=((5, 1, 1, "0", 8),))
        with self.assertRaisesRegex(ValueError, "仅拆分"):
            play(Policies(diff_receipt_routes=diff), "checkpoint-route-diff-split")

    def test_routes_pass_validated_manifest_to_shard_assembly(self):
        need = {5: frozenset({1, 2}), 3: frozenset({7})}

        def validate(batches, width, routes):
            rules = tuple(routes)
            self.assertEqual(width, 4)
            if batches == (5,):
                self.assertIn((5, 1, "00"), rules)
                raise ValueError("重叠")
            self.assertEqual(batches, (5, 3))
            self.assertCountEqual(rules, ((3, 7, ""), (5, 1, "10"), (5, 2, "11"), (5, 1, "0")))
            return need

        def assemble(version, required, packets):
            self.assertEqual(version, 8)
            self.assertIs(required, need)
            self.assertEqual(tuple(packets), ((8, 3, 7, 0), (8, 5, 1, 6), (8, 5, 2, -2)))
            return 8, (5, 3), ((5, 4),)

        policy = Policies(validate_receipt_routes=validate, assemble_receipt_shards=Mock(side_effect=assemble))
        self.assertIn("覆盖完整", play(policy, "checkpoint-routes-overlap")[0])
        policy.assemble_receipt_shards.assert_not_called()
        self.assertIn("净贡献 4", play(policy, "checkpoint-routes-flow")[0])
        policy.assemble_receipt_shards.assert_called_once()

    def test_routes_rejects_acceptance_based_only_on_total_size(self):
        policy = Policies(validate_receipt_routes=Mock(return_value={5: frozenset({1, 2})}))
        with self.assertRaisesRegex(ValueError, "前缀重叠"):
            play(policy, "checkpoint-routes-overlap")

    def test_shards_flow_passes_sparse_totals_to_refinement(self):
        def assemble(version, need, packets):
            self.assertEqual(version, 8)
            self.assertEqual(tuple(need), (5, 3, 4))
            self.assertTrue(all(shards == {0, 1} for shards in need.values()))
            data = tuple(packets)
            self.assertEqual(data.count((8, 4, 0, 0)), 2)
            self.assertIn((7, 4, 1, 6), data)
            self.assertNotIn((8, 4, 1, 6), data)
            return 8, (5, 3), ((5, 4),)

        def refine(report, claims, prior, fetch):
            self.assertEqual(prior, ("unknown",) * 3)
            reply = fetch(report[0], claims[0][2], tuple(c[1] for c in claims))
            self.assertEqual(reply, (8, (5, 3), ((5, 4),)))
            return "supported", "supported", "unknown"

        policy = Policies(assemble_receipt_shards=assemble, refine_receipt_claims=Mock(side_effect=refine))
        self.assertIn("相抵为零", play(policy, "checkpoint-shards-repeat")[0])
        policy.refine_receipt_claims.assert_not_called()
        self.assertIn("金额仍未知", play(policy, "checkpoint-shards-flow")[0])
        policy.refine_receipt_claims.assert_called_once()

    def test_shards_rejects_counting_duplicate_as_coverage(self):
        assemble = Mock(return_value=(8, (5, 3, 4), ((5, 4),)))
        with self.assertRaisesRegex(ValueError, "分片覆盖"):
            play(Policies(assemble_receipt_shards=assemble), "checkpoint-shards-repeat")

    def test_refine_flow_shares_one_sparse_response(self):
        prior = ("unknown",) * 5 + ("supported",)
        verify = Mock(return_value=prior)

        def refine(report, claims, verdicts, fetch):
            self.assertEqual(report[0], 8)
            self.assertEqual([c[1] for c in claims], [5, 3, 4, 5, 5, None])
            self.assertEqual(verdicts, prior)
            self.assertEqual(fetch(8, (4, 2), (5, 3, 4)), (8, (3, 5), ((5, 4),)))
            return ("supported", "supported", "unknown", "contradicted", "unknown", "supported")

        policy = Policies(verify_receipt_claims=verify, refine_receipt_claims=refine)
        self.assertIn("未查完", play(policy, "checkpoint-refine-partial")[0])
        verify.assert_not_called()
        self.assertIn("版本 7", play(policy, "checkpoint-refine-flow")[0])
        verify.assert_called_once()

    def test_refine_rejects_unfinished_batch_as_zero(self):
        def guess(report, claims, verdicts, fetch):
            fetch(8, (4, 2), (5, 3, 4))
            return ("supported", "supported", "supported", "contradicted", "unknown", "supported")

        with self.assertRaisesRegex(ValueError, "缺行"):
            play(Policies(refine_receipt_claims=guess), "checkpoint-refine-partial")

    def test_verdict_flow_uses_revised_diagnosis(self):
        result = (8, (3, 4, 15), (((4, 2, 10),), 6, 1), ((3, (8, 3, 8)),))

        def diagnose(summary, load, find, attribute, probe, attempts):
            summary()
            load(1, 2)
            summary()
            load(3, 4)
            return result

        verify = Mock(return_value=("supported", "unknown", "contradicted", "supported", "unknown"))
        policy = Policies(verify_receipt_claims=verify, diagnose_receipt_cost=Mock(side_effect=diagnose))
        self.assertIn("金额未知", play(policy, "checkpoint-verdict-amount")[0])
        policy.diagnose_receipt_cost.assert_not_called()
        self.assertIn("版本 7", play(policy, "checkpoint-verdict-flow")[0])
        policy.diagnose_receipt_cost.assert_called_once()
        diagnosis, claims = verify.call_args.args
        self.assertIs(diagnosis, result)
        self.assertEqual(claims[:2], ((8, 4, (4, 2), None), (8, 4, (4, 2), 10)))
        self.assertEqual(claims[-1][0], 7)

    def test_verdict_rejects_assuming_same_amount(self):
        verify = Mock(return_value=("supported", "supported", "contradicted", "supported", "unknown"))
        with self.assertRaisesRegex(ValueError, "金额不变"):
            play(Policies(verify_receipt_claims=verify), "checkpoint-verdict-amount")

    def test_diagnose_revision_and_flow_supply_two_distinct_snapshots(self):
        report = (((4, 2, 10),), 6, 1)
        changes = ((3, (8, 3, 8)),)

        def exercise(summary, load, find, attribute, probe, attempts):
            self.assertEqual(attempts, 2)
            version, rows = summary()
            self.assertEqual((version, find(rows, 2, 4)), (7, (1, 2, 15)))
            self.assertEqual(load(1, 2)[0], 8)
            version, rows = summary()
            data = tuple(rows)
            self.assertEqual((version, find(iter(data), 2, 4)), (8, (3, 4, 15)))
            revision, details = load(3, 4)
            items = tuple(details)
            self.assertEqual((revision, len(items)), (8, 6))
            self.assertEqual(attribute((3, 4, 15), data, items, 1), report)
            self.assertEqual(probe((4, 2, 10), items), changes)
            return 8, (3, 4, 15), report, changes

        find = Mock(side_effect=[(1, 2, 15), (3, 4, 15)])
        policy = Policies(diagnose_receipt_cost=exercise, find_receipt_overrun=find,
                          attribute_receipt_overrun=Mock(return_value=report),
                          probe_receipt_leader=Mock(return_value=changes))
        self.assertIn("版本 8", play(policy, "checkpoint-diagnose-revision")[0])
        find.assert_not_called()
        self.assertIn("超支 15", play(policy, "checkpoint-diagnose-flow")[0])
        self.assertEqual(find.call_count, 2)

    def test_diagnose_rejects_report_without_rereading_summary(self):
        fake = Mock(return_value=(8, (3, 4, 15), (((4, 2, 10),), 6, 1), ((3, (8, 3, 8)),)))
        with self.assertRaisesRegex(ValueError, "重新定位"):
            play(Policies(diagnose_receipt_cost=fake), "checkpoint-diagnose-revision")

    def test_leaveout_keeps_details_outside_the_top_rank(self):
        captured = []

        def attribute(span, rows, details, k):
            self.assertEqual((span, k), ((3, 4, 15), 1))
            captured.extend(details)
            for batch, _, actual, baseline in rows:
                charges = [d for d in captured if d[0] == batch]
                self.assertEqual((sum(d[3] for d in charges), sum(d[4] for d in charges)),
                                 (actual, baseline))
            return ((4, 2, 10),), 6, 1

        def probe(leader, details):
            self.assertEqual(leader, (4, 2, 10))
            self.assertEqual(list(details), captured)
            self.assertIn((3, 8, 3, 1, 10), captured)
            return ((3, (8, 3, 8)),)

        policy = Policies(attribute_receipt_overrun=attribute, probe_receipt_leader=probe)
        self.assertIn("净节省 1", play(policy, "checkpoint-leaveout-flow")[0])

    def test_leaveout_rejects_amount_only_change(self):
        probe = Mock(return_value=((3, (8, 3, 8)), (4, (4, 2, 8))))
        with self.assertRaisesRegex(ValueError, "仅金额变化"):
            play(Policies(probe_receipt_leader=probe), "checkpoint-leaveout-flip")

    def test_attribution_receives_selected_span_and_all_details(self):
        def find(rows, low, high):
            self.assertEqual((low, high), (2, 4))
            self.assertEqual([r[2] - r[3] for r in rows], [-6, 4, 4, -6])
            return 3, 4, 8

        def attribute(span, rows, details, k):
            self.assertEqual((span, k), ((3, 4, 8), 1))
            self.assertEqual([r[0] for r in rows], [2, 3, 4, 5])
            self.assertEqual(sorted(details), [(3, 4, 2, 18, 10), (3, 8, 3, 6, 10),
                                               (4, 4, 2, 12, 10), (4, 6, 1, 12, 10)])
            return ((4, 2, 10),), 2, 4

        policy = Policies(find_receipt_overrun=find, attribute_receipt_overrun=attribute)
        self.assertIn("净超支 8", play(policy, "checkpoint-attribution-flow")[0])

    def test_attribution_requires_rejection_and_clean_retry(self):
        report = (((4, 2, 10),), 2, 4)
        attribute = Mock(side_effect=[report, ValueError("两列不符"), report])
        policy = Policies(attribute_receipt_overrun=attribute)
        with self.assertRaisesRegex(ValueError, "差额相同"):
            play(policy, "checkpoint-attribution-offset")
        self.assertIn("抵扣", play(policy, "checkpoint-attribution-offset")[0])
        self.assertEqual([len(tuple(call.args[2])) for call in attribute.call_args_list], [5, 5, 4])

    def test_overrun_flow_passes_independent_batches_and_streams_costs(self):
        costs = (24, 14, 24, 24, 14, 14, 14)
        rows = tuple((i, 2, cost, 20) for i, cost in enumerate(costs, 1))

        def run(batches, window, rates, fee, choose):
            self.assertEqual((window, rates, fee), (1, {(4, 2): 1}, 10))
            for previous, current in zip(batches, batches[1:]):
                self.assertEqual(choose(previous), 2)
                self.assertGreater(current[0][0] - previous[-1][0], 2)
            self.assertEqual([b[2][0] - b[1][0] for b in batches], [2, 8, 2, 8, 8, 2, 2, 2])
            return rows

        def find(stream, low, high):
            self.assertIs(iter(stream), stream)
            self.assertEqual((tuple(stream), low, high), (rows, 2, 4))
            return 3, 4, 8

        policy = Policies(backtest_receipt_grace=run, find_receipt_overrun=find)
        self.assertIn("超支 8", play(policy, "checkpoint-overrun-flow")[0])

    def test_overrun_rejects_interval_across_missing_batch(self):
        find = Mock(side_effect=[(3, 5, 8), (1, 3, 2)])
        policy = Policies(find_receipt_overrun=find)
        with self.assertRaisesRegex(ValueError, "缺少第 4 批"):
            play(policy, "checkpoint-overrun-gap")
        self.assertIn("超支 2", play(policy, "checkpoint-overrun-gap")[0])

    def test_backtest_replays_only_previous_batch(self):
        choose = Mock(side_effect=[(2, 14, 1), (0, 20, 2), (2, 14, 1)])

        def run(batches, window, rates, fee, select):
            self.assertEqual((window, rates, fee), (1, {(4, 2): 1}, 10))
            self.assertEqual([batch[2][0] - batch[1][0] for batch in batches], [2, 8, 2, 2])
            self.assertEqual([select(batch) for batch in batches[:-1]], [2, 0, 2])
            return ((1, 2, 24, 20), (2, 0, 20, 20), (3, 2, 14, 20))

        policy = Policies(backtest_receipt_grace=run, choose_receipt_grace=choose)
        self.assertIn("多花 4", play(policy, "checkpoint-backtest-shift")[0])
        choose.assert_not_called()
        self.assertIn("合计 58", play(policy, "checkpoint-backtest-flow")[0])
        self.assertEqual([call.args[0][0][0] for call in choose.call_args_list], [0, 30, 60])

    def test_backtest_rejects_current_batch_in_training(self):
        def leak(batches, window, rates, fee, select):
            select(batches[1])

        with self.assertRaisesRegex(ValueError, "上一批"):
            play(Policies(backtest_receipt_grace=leak), "checkpoint-backtest-shift")

    def test_tune_replays_selected_grace_only_in_flow(self):
        choose = Mock(side_effect=[(0, 35, 5), (2, 44, 3)] * 2)
        defer = Mock(return_value=((6, 4, 2), (6, 8, 3), (12, 4, 2)))
        policy = Policies(choose_receipt_grace=choose, defer_receipt_unpins=defer)
        self.assertIn("35 和 44", play(policy, "checkpoint-tune-cost")[0])
        defer.assert_not_called()
        self.assertIn("空闲费 14", play(policy, "checkpoint-tune-flow")[0])
        events, rates, fee, limit = choose.call_args.args
        self.assertEqual((rates, fee, limit), ({(4, 2): 1, (8, 3): 2}, 10, 10))
        self.assertEqual([row[0] for row in events], [0, 1, 3, 4, 9, 10])
        defer.assert_called_once_with(events, 2)

    def test_tune_rejects_tie_and_wrong_replay_with_right_count(self):
        choose = Mock(side_effect=[(2, 35, 3), (0, 35, 5), (2, 44, 3)])
        defer = Mock(return_value=((6, 4, 2), (6, 8, 3), (11, 4, 2)))
        policy = Policies(choose_receipt_grace=choose, defer_receipt_unpins=defer)
        with self.assertRaisesRegex(ValueError, "更短"):
            play(policy, "checkpoint-tune-cost")
        with self.assertRaisesRegex(ValueError, "注销时间表"):
            play(policy, "checkpoint-tune-flow")

    def test_grace_flow_uses_logical_releases_before_delaying_writes(self):
        a, b = (4, 2), (8, 3)
        plan = Mock(return_value=((), (), (b,), (a,), (), (a,)))
        events = ((0, (a, b), ()), (1, (), ()), (2, (), (b,)),
                  (2, (), (a,)), (5, (a,), ()), (6, (), (a,)))

        def defer(actual, grace):
            self.assertEqual(actual, events)
            return {3: ((5, 8, 3), (9, 4, 2)),
                    2: ((4, 4, 2), (4, 8, 3), (8, 4, 2))}[grace]

        policy = Policies(plan_receipt_unpins=plan, defer_receipt_unpins=Mock(side_effect=defer))
        self.assertIn("注销两次", play(policy, "checkpoint-grace-boundary")[0])
        plan.assert_not_called()
        self.assertIn("注销三次", play(policy, "checkpoint-grace-flow")[0])
        plan.assert_called_once()
        self.assertEqual([call.args[1] for call in policy.defer_receipt_unpins.call_args_list],
                         [3, 2, 3, 2])

    def test_grace_rejects_expired_timer_after_reuse(self):
        defer = Mock(return_value=((5, 4, 2), (5, 8, 3), (9, 4, 2)))
        with self.assertRaisesRegex(ValueError, "旧定时器"):
            play(Policies(defer_receipt_unpins=defer), "checkpoint-grace-boundary")

    def test_unpin_flow_uses_new_registrations_from_both_tasks(self):
        def pin(db, owner, blocks):
            self.assertEqual(owner, "A")
            if blocks[0] == (4, 2):
                db.execute("INSERT INTO receipt_pin VALUES (4, 2, 'A'), (8, 3, 'A')")
                return ((4, 2), (8, 3))
            return ()

        plan = Mock(return_value=((), (), ((4, 2),), ((8, 3),)))
        policy = Policies(plan_receipt_unpins=plan, pin_receipt_batch=Mock(side_effect=pin))
        self.assertIn("外部登记", play(policy, "checkpoint-unpin-overlap")[0])
        policy.pin_receipt_batch.assert_not_called()
        self.assertIn("乙退出释放", play(policy, "checkpoint-unpin-flow")[0])
        self.assertEqual(policy.pin_receipt_batch.call_count, 2)
        self.assertEqual(plan.call_args.args[0], (
            ("甲", ((4, 2), (8, 3), (6, 3)), ((4, 2), (8, 3))),
            ("乙", ((6, 3), (8, 3), (8, 3)), ()),
            ("甲", None, ()), ("乙", None, ())))

    def test_unpin_rejects_early_release_of_shared_block(self):
        plan = Mock(return_value=((), (), ((4, 2), (8, 3)), ()))
        with self.assertRaisesRegex(ValueError, "乙仍需要"):
            play(Policies(plan_receipt_unpins=plan), "checkpoint-unpin-overlap")

    def test_batchpin_stale_rejects_partial_registration(self):
        policy = Policies(pin_receipt_batch=Mock(return_value=None))
        self.assertIn("已换代", play(policy, "checkpoint-batchpin-stale")[0])

        def partial(db, owner, blocks):
            db.execute("INSERT INTO receipt_pin VALUES (4, 2, 'C')")

        with self.assertRaisesRegex(ValueError, "部分登记"):
            play(Policies(pin_receipt_batch=partial), "checkpoint-batchpin-stale")

    def test_batchpin_flow_observes_both_orders(self):
        events = []

        def remove(db, key, gen):
            events.append((key, gen))
            if key == 8:
                db.execute("DELETE FROM receipt_block WHERE block_id = 8")
                return True
            self.assertEqual(db.execute("SELECT owner FROM receipt_pin WHERE block_id = 4")
                             .fetchall(), [("D",)])
            return False

        def pin(db, owner, blocks):
            self.assertEqual(owner, "D")
            self.assertIsNone(db.execute("SELECT * FROM receipt_block WHERE block_id = 8").fetchone())
            events.append(blocks)
            if blocks[-1] == (8, 3):
                return None
            db.execute("INSERT INTO receipt_pin VALUES (4, 2, 'D'), (6, 3, 'D')")
            return blocks

        policy = Policies(pin_receipt_batch=pin, remove_idle_receipt=remove)
        self.assertIn("受到保护", play(policy, "checkpoint-batchpin-flow")[0])
        self.assertEqual(events, [(8, 3), ((4, 2), (8, 3)), ((4, 2), (6, 3)), (4, 2)])

    def test_delete_scenarios_use_live_store_and_caller_rollback(self):
        def remove(db, key, gen):
            self.assertTrue(db.in_transaction)
            if key == 8:
                db.execute("DELETE FROM receipt_block WHERE block_id = 8")
                return True
            return False

        def sweep(old, new, attempt):
            self.assertEqual(old, new)
            self.assertEqual(old, ((8, 3, False), (6, 3, False), (4, 1, False)))
            self.assertFalse(attempt(4, 1))
            self.assertFalse(attempt(6, 3))
            self.assertTrue(attempt(8, 3))
            return ((8, 3),)

        policy = Policies(remove_idle_receipt=remove, sweep_receipt_blocks=Mock(side_effect=sweep))
        self.assertIn("回滚后恢复", play(policy, "checkpoint-delete-rollback")[0])
        policy.sweep_receipt_blocks.assert_not_called()
        self.assertIn("仅删除 8/3", play(policy, "checkpoint-delete-flow")[0])
        policy.sweep_receipt_blocks.assert_called_once()

    def test_delete_scene_rejects_success_without_delete(self):
        policy = Policies(remove_idle_receipt=Mock(side_effect=[False, False, True]))
        with self.assertRaisesRegex(ValueError, "调用方事务"):
            play(policy, "checkpoint-delete-rollback")

    def test_sweep_race_checks_attempts_even_when_report_is_correct(self):
        def sweep(old, new, remove):
            self.assertFalse(remove(6, 3))
            self.assertTrue(remove(8, 1))
            return ((8, 1),)

        policy = Policies(sweep_receipt_blocks=sweep)
        self.assertIn("被抢占", play(policy, "checkpoint-sweep-race")[0])
        fake = Policies(sweep_receipt_blocks=Mock(return_value=((8, 1),)))
        with self.assertRaisesRegex(ValueError, "换代"):
            play(fake, "checkpoint-sweep-race")

    def test_sweep_after_lost_discard_queue(self):
        def execute(weights, steps, capacity, write, discard):
            write(4, steps[0], 2)
            write(5, steps[1], 9)
            discard(4)
            return 5, 7, 10

        def sweep(old, new, remove):
            self.assertEqual(old, ((4, 1, False), (5, 1, True)))
            self.assertEqual(old, new)
            self.assertTrue(remove(4, 1))
            return ((4, 1),)

        policy = Policies(execute_receipt_merges=execute, sweep_receipt_blocks=sweep)
        self.assertIn("仍可读", play(policy, "checkpoint-sweep-flow")[0])

    def test_merge_quota_scenarios_distinguish_peak_from_final_size(self):
        steps = ((1, 3), (2, 4, 0))
        plan = Mock(return_value=(12, steps))

        def execute(weights, selected, capacity, write, discard):
            self.assertEqual((weights, selected), ((6, 1, 2, 1), steps))
            self.assertEqual(write(4, selected[0], 2), 1)
            if capacity == 9:
                discard(4)
                return None
            self.assertEqual(capacity, 10)
            self.assertEqual(write(5, selected[1], 9), 7)
            discard(4)
            return 5, 7, 10

        policy = Policies(plan_receipt_merges=plan, execute_receipt_merges=execute)
        self.assertIn("未开始第二次", play(policy, "checkpoint-quota-tight")[0])
        plan.assert_not_called()
        self.assertIn("实际占 7", play(policy, "checkpoint-quota-flow")[0])
        plan.assert_called_once_with((6, 1, 2, 1), 3)

    def test_merge_quota_rejects_leaked_temporary_block(self):
        def leak(weights, steps, capacity, write, discard):
            write(4, steps[0], 2)
            return None

        with self.assertRaisesRegex(ValueError, "回收顺序"):
            play(Policies(execute_receipt_merges=leak), "checkpoint-quota-tight")

    def test_fanin_flow_feeds_deduplicated_output_to_second_round(self):
        groups = []

        def merge(sources):
            groups.append(tuple(tuple(v for v, _ in source()) for source in sources))
            versions = (7,) if len(groups) == 1 else range(1, 8)
            return ((v, (2, "running", v)) for v in versions)

        plan = Mock(return_value=(12, ((1, 3), (2, 4, 0))))
        policy = Policies(plan_receipt_merges=plan, merge_receipt_streams=merge)
        self.assertIn("14", play(policy, "checkpoint-fanin-plan")[0])
        plan.assert_called_once_with((6, 1, 2, 1), 3)
        self.assertEqual(groups, [])
        self.assertIn("实际输入共 11 条", play(policy, "checkpoint-fanin-flow")[0])
        self.assertEqual(groups, [((7,), (7,)), ((6, 7), (7,), (1, 2, 3, 4, 5, 6))])

    def test_fanin_rejects_full_first_round_before_opening_streams(self):
        merge = Mock()
        plan = Mock(return_value=(14, ((1, 3, 2), (4, 0))))
        policy = Policies(plan_receipt_merges=plan, merge_receipt_streams=merge)
        with self.assertRaisesRegex(ValueError, "首轮路数"):
            play(policy, "checkpoint-fanin-flow")
        merge.assert_not_called()

    def test_multi_receipt_flow_keeps_three_blocks_open_until_needed(self):
        def stream(pin, keys, block):
            with pin() as generation, block(generation, next(keys(generation))) as rows:
                yield from rows

        def sample(factories):
            a, b, c = [factory() for factory in factories]
            with closing(a), closing(b), closing(c):
                first, second, third = next(a), next(b), next(c)
                yield first
                yield second
                self.assertEqual(next(a), third)
                self.assertEqual(next(b), third)
                yield third
                yield next(c)

        policy = Policies(stream_receipt_archive=Mock(side_effect=stream), merge_receipt_streams=sample)
        self.assertIn("1、2、3、5", play(policy, "checkpoint-multi-flow")[0])
        self.assertEqual(policy.stream_receipt_archive.call_count, 3)

    def test_multi_receipt_conflict_cannot_use_majority(self):
        def sample(factories):
            a, b, c = [tuple(factory()) for factory in factories]
            self.assertEqual(a[1], b[1])
            self.assertNotEqual(a[1], c[0])
            yield a[0]
            yield b[0]
            yield a[1]

        with self.assertRaisesRegex(ValueError, "多数票"):
            play(Policies(merge_receipt_streams=sample), "checkpoint-multi-conflict")

    def test_stream_fixture_replaces_same_key_between_reads(self):
        @contextmanager
        def pin(store):
            store.readers[1] = 1
            yield 1
            self.assertEqual(store.current, 2)
            self.assertNotEqual(store.images[1][1]["b"], store.images[2][1]["b"])
            del store.readers[1], store.images[1]

        def sample(acquire, keys, block):
            with acquire() as generation:
                self.assertEqual(tuple(keys(generation)), ("a", "b"))
                with block(1, "a") as first:
                    yield next(first)
                with block(1, "b") as second:
                    yield next(second)

        policy = Policies(stream_receipt_archive=sample, pin_receipt_archive=Mock(side_effect=pin))
        self.assertIn("未打开 b", play(policy, "checkpoint-stream-stop")[0])
        policy.pin_receipt_archive.assert_not_called()
        self.assertIn("回收旧代次", play(policy, "checkpoint-stream-flow")[0])
        policy.pin_receipt_archive.assert_called_once()

    def test_stream_rejects_closing_before_first_delivery(self):
        def eager(pin, keys, block):
            with pin() as generation, block(generation, "a") as rows:
                row = next(rows)
            yield row

        with self.assertRaisesRegex(ValueError, "首次暂停"):
            play(Policies(stream_receipt_archive=eager), "checkpoint-stream-stop")

    def test_archive_publication_preserves_only_pinned_images(self):
        blocks = {"a": b"old"}
        store = ReceiptArchive((), blocks)
        blocks["a"] = b"new"
        self.assertEqual(store.images[1][1]["a"], b"old")
        with self.assertRaises(TypeError):
            store.images[1][1]["a"] = b"other"
        store.readers[1] = 2
        store.publish((), blocks)
        store.publish((), {"a": b"latest"})
        self.assertEqual(set(store.images), {1, 3})
        self.assertEqual(store.images[3][1]["a"], b"latest")
        self.assertEqual(store.readers, {1: 2})

    def test_pin_scene_uses_old_index_before_same_name_replacement(self):
        @contextmanager
        def fixture(store):
            store.readers[1] = 1
            yield 1
            self.assertEqual(store.current, 2)
            self.assertNotEqual(store.images[1][1]["a"], store.images[2][1]["a"])
            del store.readers[1], store.images[1]

        def locate(size, lookup, first, last):
            self.assertEqual((size, first, last), (1, 1, 1))
            meta = lookup(0)
            self.assertEqual(meta[:3], ("a", 1, 1))
            return ((*meta, 1, 1),)

        policy = Policies(pin_receipt_archive=fixture, locate_receipt_blocks=Mock(side_effect=locate))
        self.assertIn("旧块回收", play(policy, "checkpoint-pin-switch")[0])
        policy.locate_receipt_blocks.assert_not_called()
        self.assertIn("第 1 代", play(policy, "checkpoint-pin-flow")[0])
        policy.locate_receipt_blocks.assert_called_once()

    def test_index_preserves_whole_block_metadata_for_partial_reads(self):
        def locate(size, lookup, first, last):
            self.assertEqual((size, first, last), (2, 3, 5))
            a, b = lookup(0), lookup(1)
            self.assertEqual((a[:3], b[:3]), (("z", 1, 3), ("a", 4, 3)))
            return ((*a, 3, 3), (*b, 4, 5))

        def decode(block, base, count, checksum, first, last):
            self.assertEqual((len(block), count, checksum), (75, 3, zlib.crc32(block)))
            self.assertEqual(int.from_bytes(block[:8], "big"), base)
            return tuple((v, (2, "running", v)) for v in range(first, last + 1))

        decoder = Mock(side_effect=decode)
        policy = Policies(locate_receipt_blocks=locate, decode_receipt_block=decoder)
        self.assertIn("交付版本 3、4、5", play(policy, "checkpoint-index-flow")[0])
        self.assertEqual([c.args[-2:] for c in decoder.call_args_list], [(3, 3), (4, 5)])

    def test_index_gap_stops_before_decoding(self):
        def locate(size, lookup, first, last):
            self.assertEqual((lookup(0)[1:3], lookup(1)[1:3]), ((1, 3), (5, 3)))
            return None

        decoder = Mock()
        policy = Policies(locate_receipt_blocks=locate, decode_receipt_block=decoder)
        self.assertIn("版本 4 缺失", play(policy, "checkpoint-index-gap")[0])
        decoder.assert_not_called()

    def test_block_detects_damage_outside_requested_slice(self):
        rows = ((2, (2, "running", 2)), (3, (2, "running", 3)))
        decode = Mock(side_effect=[rows, ValueError("crc")])
        policy = Policies(decode_receipt_block=decode)
        self.assertIn("拒绝交付", play(policy, "checkpoint-block-corrupt")[0])
        clean, damaged = [call.args for call in decode.call_args_list]
        self.assertEqual(clean[1:], (1, 4, zlib.crc32(clean[0]), 2, 3))
        self.assertEqual(clean[1:], damaged[1:])
        self.assertEqual(len(clean[0]), 100)
        self.assertNotEqual(clean[0][:25], damaged[0][:25])
        self.assertEqual(clean[0][25:], damaged[0][25:])
        with self.assertRaisesRegex(ValueError, "整块"):
            play(Policies(decode_receipt_block=Mock(return_value=rows)), "checkpoint-block-corrupt")

    def test_block_feeds_archive_iterator_to_bridge(self):
        rows = tuple((v, (2, "running", v)) for v in range(1, 6))

        def bridge(after, head, capacity, read, archive):
            self.assertEqual((after, head, capacity), (1, 5, 3))
            self.assertEqual(read(2, 3), ("data", 5, rows[2:]))
            saved = archive(2, 3)
            self.assertIs(iter(saved), saved)
            self.assertEqual(tuple(saved), rows[1:3])
            return "ok", rows[1:]

        decode = Mock(return_value=rows[1:3])
        policy = Policies(bridge_receipt_gap=bridge, decode_receipt_block=decode)
        self.assertIn("连续交付", play(policy, "checkpoint-block-flow")[0])
        decode.assert_called_once()
        block, *meta = decode.call_args.args
        self.assertEqual(meta, [1, 4, zlib.crc32(block), 2, 3])

    def test_bridge_captures_ring_before_archive_overwrites_it(self):
        rows = tuple((v, (2, "running", v)) for v in range(1, 7))
        rings = []

        def read(ring, cursor, limit):
            self.assertEqual((cursor, limit, ring.signal.version), (2, 3, 5))
            self.assertEqual(ring.slots[2], rows[2])
            rings.append(ring)
            return "data", 5, rows[2:5]

        def bridge(after, head, capacity, snapshot, archive):
            self.assertEqual((after, head, capacity), (1, 5, 3))
            self.assertEqual(snapshot(2, 3), ("data", 5, rows[2:5]))
            self.assertEqual(tuple(archive(2, 3)), rows[1:3])
            self.assertEqual(rings[0].slots[2], rows[5])
            return "ok", rows[1:5]

        policy = Policies(bridge_receipt_gap=bridge, read_receipt_ring=read)
        self.assertIn("版本 6 留给下一轮", play(policy, "checkpoint-bridge-flow")[0])

    def test_bridge_rejects_partial_delivery_on_conflict(self):
        def bridge(after, head, capacity, read, archive):
            memory = read(2, 3)[2]
            saved = tuple(archive(2, 3))
            self.assertEqual(saved[-1][0], memory[0][0])
            self.assertNotEqual(saved[-1][1], memory[0][1])
            return "conflict", saved[:1]

        with self.assertRaisesRegex(ValueError, "不得交付"):
            play(Policies(bridge_receipt_gap=bridge), "checkpoint-bridge-conflict")

    def test_ring_overwrites_oldest_and_rejects_late_append(self):
        with self.assertRaises(ValueError):
            ReceiptRing(0)
        ring = ReceiptRing(2)
        for i in (1, 2, 3):
            ring.append((2, "running", i))
        ring.close()
        with self.assertRaises(RuntimeError):
            ring.append((2, "done", 4))
        self.assertEqual(ring.signal.version, 3)
        self.assertTrue(ring.signal.closed)
        self.assertEqual(ring.slots, [(3, (2, "running", 3)), (2, (2, "running", 2))])

    def test_ring_changes_between_notification_and_read(self):
        def wait(signal, seen, deadline, now):
            self.assertEqual((signal.version, signal.closed, deadline, now()), (4, False, 0, 0))
            return "changed", 4

        def read(ring, after, limit):
            self.assertEqual((ring.signal.version, ring.signal.closed, limit), (5, True, 2))
            return {1: ("gap", 5, ()), 2: ("data", 5, (ring.slots[2], ring.slots[0])),
                    4: ("data", 5, (ring.slots[1],))}[after]

        policy = Policies(await_receipt_signal=Mock(side_effect=wait), read_receipt_ring=read)
        self.assertIn("补回版本 2", play(policy, "checkpoint-ring-wrap")[0])
        policy.await_receipt_signal.assert_not_called()
        self.assertIn("终态没有遗漏", play(policy, "checkpoint-ring-flow")[0])
        self.assertEqual([c.args[1] for c in policy.await_receipt_signal.call_args_list], [1, 2])

    def test_signal_publishes_under_lock_and_stops_after_close(self):
        signal = ReceiptSignal()
        original = signal.changed.notify_all
        signal.changed.notify_all = Mock(wraps=original)
        signal.publish()
        signal.publish()
        signal.close()
        with self.assertRaisesRegex(RuntimeError, "关闭"):
            signal.publish()
        self.assertEqual((signal.version, signal.closed), (2, True))
        self.assertEqual(signal.changed.notify_all.call_count, 3)

    def test_signal_flow_rechecks_queue_before_final_close(self):
        def resume(order, step):
            def tick(version):
                delivered, pending = step(order)
                return ("done" if version else "parked", delivered, pending)
            return tick

        def wait(signal, seen, deadline, now):
            self.assertEqual((signal.version, signal.closed, deadline, now()), (1, True, 10, 10))
            return ("changed" if seen == 0 else "closed", 1)

        policy = Policies(resume_receipt_poll=Mock(side_effect=resume), await_receipt_signal=wait)
        self.assertIn("版本 1", play(policy, "checkpoint-signal-close")[0])
        policy.resume_receipt_poll.assert_not_called()
        self.assertIn("已关闭", play(policy, "checkpoint-signal-flow")[0])
        policy.resume_receipt_poll.assert_called_once()
        with self.assertRaisesRegex(ValueError, "未读版本"):
            play(Policies(await_receipt_signal=Mock(return_value=("closed", 1))), "checkpoint-signal-close")

    def test_park_skips_unchanged_queue_until_new_version(self):
        def resume(waiting, step):
            self.assertEqual(waiting, (9, 8))
            ticks = iter(((4, waiting), (4, (8, 9)), (4, None), (5, waiting)))

            def tick(version):
                expected, order = next(ticks)
                self.assertEqual(version, expected)
                if order is None:
                    return "parked", (), waiting
                delivery, pending = step(order)
                return ("parked" if pending == waiting else "runnable", delivery, pending)

            return tick

        def schedule(order, limit, pull):
            self.assertEqual(limit, 1)
            status, row = pull(order[0])
            if status == "empty":
                return (), order[::-1]
            return ((order[0], row),), order[1:]

        policy = Policies(resume_receipt_poll=resume, schedule_receipt_waiters=Mock(side_effect=schedule))
        self.assertIn("读取三次", play(policy, "checkpoint-park-idle")[0])
        policy.schedule_receipt_waiters.assert_not_called()
        self.assertIn("继续等待", play(policy, "checkpoint-park-flow")[0])
        self.assertEqual(policy.schedule_receipt_waiters.call_count, 3)

    def test_park_rejects_busy_polling(self):
        def resume(waiting, step):
            def tick(version):
                step(waiting)
                step(waiting[::-1])
                return "runnable", (), waiting[::-1]
            return tick

        with self.assertRaisesRegex(ValueError, "暂停"):
            play(Policies(resume_receipt_poll=resume), "checkpoint-park-idle")

    def test_waiters_release_buffer_without_claiming_absent_epoch(self):
        def route(inbox, capacity):
            self.assertEqual(capacity, 1)
            self.assertEqual(tuple(inbox), ((8, 2, "running", 3), (6, 2, "cancelled", 1),
                                            (9, 2, "done", 4)))
            return pull

        def schedule(waiting, limit, request):
            self.assertEqual((waiting, limit), ((9, 8), 3))
            self.assertEqual(request(9), ("blocked", 6))
            return ((8, request(8)[1]), (9, request(9)[1])), ()

        pull = Mock(side_effect=[("blocked", 6), ("ready", (2, "running", 3)),
                                 ("ready", (2, "done", 4)), ("ready", (2, "cancelled", 1))])
        policy = Policies(route_review_receipts=route, schedule_receipt_waiters=schedule)
        self.assertIn("重试成功", play(policy, "checkpoint-waiters-flow")[0])
        self.assertEqual([call.args[0] for call in pull.call_args_list], [9, 8, 9, 6])

    def test_waiters_preserve_priority_across_budget_boundary(self):
        def schedule(waiting, limit, request):
            self.assertEqual((waiting, limit), ((9, 7, 8), 1))
            self.assertEqual(request(9), ("blocked", 8))
            return (), (8, 9, 7)

        policy = Policies(schedule_receipt_waiters=schedule)
        self.assertIn("先唤醒", play(policy, "checkpoint-waiters-yield")[0])
        stale = Policies(schedule_receipt_waiters=Mock(return_value=((), (9, 7, 8))))
        with self.assertRaisesRegex(ValueError, "唤醒顺序"):
            play(stale, "checkpoint-waiters-yield")

    def test_route_separates_reused_task_numbers(self):
        def route(inbox, capacity):
            self.assertEqual(capacity, 1)
            actions = iter(((9, None), (8, (2, "running", 3)), (8, (2, "done", 6)),
                            (9, (2, "cancelled", 1))))

            def pull(epoch):
                expected, receipt = next(actions)
                self.assertEqual(epoch, expected)
                if receipt is None:
                    self.assertEqual(inbox.popleft(), (8, 2, "running", 3))
                    return "blocked", 8
                if receipt[1] != "running":
                    self.assertEqual(inbox.popleft(), (epoch, *receipt))
                return "ready", receipt

            return pull

        def drain(caps, stream, limit):
            self.assertEqual(limit, 3)
            if caps == {2: 7}:
                self.assertEqual(next(stream), (2, "running", 3))
                self.assertEqual(next(stream), (2, "done", 6))
                return 6, 0, ()
            self.assertEqual(caps, {2: 2})
            self.assertEqual(next(stream), (2, "cancelled", 1))
            return 1, 0, ()

        policy = Policies(route_review_receipts=route, drain_review_cancellations=Mock(side_effect=drain))
        self.assertIn("腾出", play(policy, "checkpoint-route-full")[0])
        policy.drain_review_cancellations.assert_not_called()
        self.assertIn("收费 1", play(policy, "checkpoint-route-flow")[0])
        self.assertEqual(policy.drain_review_cancellations.call_count, 2)

    def test_route_rejects_overreading_on_block(self):
        def route(inbox, capacity):
            inbox.clear()
            return lambda epoch: ("blocked", 8)

        with self.assertRaisesRegex(ValueError, "队首"):
            play(Policies(route_review_receipts=route), "checkpoint-route-full")

    def test_drain_settles_only_cancelled_tasks(self):
        def race(items, window, start, receive, cancel):
            self.assertEqual(window, 4)
            rows = list(items)
            for i, row in enumerate(rows):
                start(i, row)
            self.assertEqual(receive((0, 1, 2, 3)), (1, True))
            cancel(2)
            cancel(3)
            self.assertEqual(receive((0,)), (0, False))
            return rows[1]

        def drain(caps, receipts, limit):
            self.assertEqual(caps, {2: 5, 3: 7})
            self.assertEqual([next(receipts) for _ in range(3)],
                             [(3, "running", 3), (2, "cancelled", 2), (3, "running", 1)])
            if limit == 3:
                return 5, 4, (3,)
            self.assertEqual(limit, 8)
            self.assertEqual(next(receipts), (3, "done", 6))
            return 8, 0, ()

        policy = Policies(race_review_sources=Mock(side_effect=race), drain_review_cancellations=drain)
        self.assertIn("可释放 3", play(policy, "checkpoint-drain-pending")[0])
        policy.race_review_sources.assert_not_called()
        self.assertIn("仍选 a", play(policy, "checkpoint-drain-flow")[0])
        policy.race_review_sources.assert_called_once()

    def test_drain_rejects_reading_beyond_budget(self):
        def drain(caps, receipts, limit):
            tuple(receipts)
            return 5, 4, (3,)

        with self.assertRaisesRegex(ValueError, "读取上限"):
            play(Policies(drain_review_cancellations=drain), "checkpoint-drain-pending")

    def test_race_waits_for_higher_priority_candidates(self):
        def rank(costs, limit):
            self.assertEqual((costs, limit), ({"shared": 5, "a": 3, "b": 3}, 8))
            yield from ((0, ()), (3, ("a",)), (3, ("b",)), (5, ("shared",)))
            self.fail("已有通过项时不能继续读")

        def race(items, window, start, receive, cancel):
            self.assertEqual(window, 4)
            for i in range(window):
                start(i, next(items))
            self.assertEqual(receive((0, 1, 2, 3)), (3, True))
            self.assertEqual(receive((0, 1, 2)), (1, True))
            cancel(2)
            self.assertEqual(receive((0,)), (0, False))
            return 3, ("a",)

        policy = Policies(rank_review_sources=rank, race_review_sources=race)
        for case in ("checkpoint-race-early", "checkpoint-race-flow"):
            self.assertIn("选择 a", play(policy, case)[0])

    def test_race_rejects_first_completion(self):
        race = Mock(return_value=(5, ("shared",)))
        with self.assertRaisesRegex(ValueError, "更早"):
            play(Policies(race_review_sources=race), "checkpoint-race-early")

    def test_rank_flow_stops_consuming_after_shared_snapshot(self):
        def rank(costs, limit):
            self.assertEqual(costs, {"shared": 5, "a": 3, "b": 3})
            self.assertEqual(limit, 8)
            yield from ((0, ()), (3, ("a",)), (3, ("b",)), (5, ("shared",)))
            self.fail("找到共享快照后不应再读")

        def select(costs, targets, supported):
            self.assertEqual(targets, {"left", "right"})
            self.assertEqual(supported(frozenset()), set())
            self.assertEqual(supported(frozenset({"a"})), {"left"})
            self.assertEqual(supported(frozenset({"b"})), {"right"})
            self.assertEqual(supported(frozenset({"shared"})), targets)
            return 5, ("shared",)

        policy = Policies(rank_review_sources=rank, select_review_sources=select)
        self.assertIn("第 4 项", play(policy, "checkpoint-rank-flow")[0])

    def test_rank_limit_preserves_uncertainty_and_tie_order(self):
        rank = Mock(return_value=iter(((0, ()), (3, ("a",)), (3, ("b",)))))
        policy = Policies(rank_review_sources=rank)
        self.assertIn("尚未检查", play(policy, "checkpoint-rank-limit")[0])
        rank.assert_called_once_with({"shared": 5, "a": 3, "b": 3}, 3)
        rank.return_value = iter(((0, ()), (3, ("b",)), (3, ("a",))))
        with self.assertRaisesRegex(ValueError, "名称排序"):
            play(policy, "checkpoint-rank-limit")

    def test_shared_source_supports_both_targets(self):
        def select(costs, targets, supported):
            self.assertEqual(costs, {"shared": 5, "a": 3, "b": 3})
            self.assertEqual(targets, {"left", "right"})
            for sources, expected in [((), set()), (("a",), {"left"}), (("b",), {"right"}),
                                      (("shared",), targets)]:
                self.assertEqual(supported(frozenset(sources)) & targets, expected)
            return 5, ("shared",)

        def ground(size, rows, direct, revoked, proofs):
            self.assertEqual((size, revoked), (2, set()))
            self.assertEqual(proofs, {"left": (("a",), ("shared",)), "right": (("b",), ("shared",))})
            trusted = {"a": {"left"}, "b": {"right"}, "shared": {"left", "right"}}
            names = direct | trusted.get(next(iter(direct), None), set())
            return tuple(row if row[0] in names else (row[0], 0, 2, ()) for row in rows)

        policy = Policies(select_review_sources=select, ground_probe_reports=Mock(side_effect=ground))
        self.assertIn("节省 1", play(policy, "checkpoint-sources-share")[0])
        policy.ground_probe_reports.assert_not_called()
        self.assertIn("费用为 5", play(policy, "checkpoint-sources-flow")[0])
        self.assertEqual(policy.ground_probe_reports.call_count, 4)

    def test_shared_source_requires_verification(self):
        policy = Policies(select_review_sources=Mock(return_value=(5, ("shared",))))
        with self.assertRaisesRegex(ValueError, "共享来源"):
            play(policy, "checkpoint-sources-share")

    def test_ground_keeps_bills_for_reconciliation(self):
        checked = (("a", 0, 4, ((1, 3),)), ("b", 0, 4, ((1, 3), (2, 4))),
                   ("source", 0, 4, ((1, 3),)), ("c", 0, 2, ((3, 5),)))
        ground = Mock(return_value=checked)
        reconcile = Mock(return_value=((0, 2), 12, None))
        policy = Policies(ground_probe_reports=ground, reconcile_probe_reports=reconcile)
        self.assertIn("只有丙", play(policy, "checkpoint-ground-cycle")[0])
        reconcile.assert_not_called()
        self.assertIn("合计 12", play(policy, "checkpoint-ground-flow")[0])
        size, rows, direct, revoked, proofs = ground.call_args.args
        self.assertEqual((size, direct, revoked), (4, {"source", "c"}, {"source"}))
        self.assertEqual(proofs, {"a": (("b",),), "b": (("a",), ("source",))})
        self.assertEqual([row[1:3] for row in rows], [(3, 4)] * 3 + [(0, 2)])
        reconcile.assert_called_once()
        self.assertEqual(tuple(reconcile.call_args.args[1]), checked)

    def test_ground_rejects_circular_support_before_merge(self):
        reconcile = Mock()
        policy = Policies(ground_probe_reports=lambda size, rows, *args: rows,
                          reconcile_probe_reports=reconcile)
        with self.assertRaisesRegex(ValueError, "循环"):
            play(policy, "checkpoint-ground-flow")
        reconcile.assert_not_called()

    def test_reconcile_transfers_before_merging_shared_bill(self):
        transfer = Mock(return_value=(1, 4, 7))
        reconcile = Mock(side_effect=[(None, 11, ("left", "right")), ((1, 2), 11, None)])
        policy = Policies(transfer_probe_evidence=transfer, reconcile_probe_reports=reconcile)
        self.assertIn("暂停定位", play(policy, "checkpoint-reconcile-conflict")[0])
        transfer.assert_not_called()
        self.assertIn("总费用 11", play(policy, "checkpoint-reconcile-flow")[0])
        transfer.assert_called_once()
        old, new, base, current, state = transfer.call_args.args
        self.assertEqual((old[1], new[1]), ((6, 1, 9), (6, 1, 11)))
        self.assertEqual((base, current, state), (12, 12, (3, 4, 7)))
        for call, lower in zip(reconcile.call_args_list, (3, 1), strict=True):
            size, reports = call.args
            self.assertEqual(size, 4)
            self.assertIs(iter(reports), reports)
            self.assertEqual(tuple(reports), (
                ("left", lower, 4, ((10, 3), (11, 4))), ("right", 0, 2, ((10, 3), (12, 4)))))

    def test_reconcile_rejects_double_billing(self):
        reconcile = Mock(return_value=(None, 14, ("left", "right")))
        with self.assertRaisesRegex(ValueError, "共享费用"):
            play(Policies(reconcile_probe_reports=reconcile), "checkpoint-reconcile-conflict")

    def test_transfer_reuses_only_evidence_from_same_snapshot(self):
        def run(costs, rounds, budget, plan, probe):
            self.assertEqual((costs, rounds, budget), ((1, 2, 3, 4), 3, 7))
            self.assertEqual(plan(costs, rounds), (7, 3))
            self.assertIs(probe(3), True)
            self.assertEqual(plan((4,), 2), (4, 1))
            self.assertIsNone(probe(4))
            self.assertEqual(plan((4,), 1), (4, 1))
            return 3, 4, 7

        transfer = Mock(side_effect=[(1, 4, 7), (0, 4, 7)])
        policy = Policies(run_revision_probes=run, transfer_probe_evidence=transfer)
        self.assertIn("只确认首行", play(policy, "checkpoint-transfer-flow")[0])
        old = ((6, 0, 8), (6, 1, 9), (6, 2, 9), (6, 3, 7))
        new = (old[0], (6, 1, 11), *old[2:])
        self.assertEqual([call.args for call in transfer.call_args_list],
                         [(old, new, 12, current, (3, 4, 7)) for current in (12, 13)])

    def test_transfer_rejects_refunding_timeout(self):
        transfer = Mock(side_effect=[(1, 4, 7), (0, 4, 0)])
        with self.assertRaisesRegex(ValueError, "旧费用"):
            play(Policies(transfer_probe_evidence=transfer), "checkpoint-transfer-edit")

    def test_replan_charges_timeout_before_retry(self):
        def run(costs, rounds, budget, plan, probe):
            self.assertEqual((costs, rounds), (tuple(range(1, 8)), 4))
            self.assertEqual(plan(costs, 4), (15, 6))
            self.assertIs(probe(6), True)
            self.assertEqual(plan((7,), 3), (7, 1))
            self.assertIsNone(probe(7))
            self.assertEqual(plan((7,), 2), (7, 1))
            if budget == 15:
                return 6, 7, 13
            self.assertEqual(budget, 20)
            self.assertIs(probe(7), False)
            return 6, 6, 20

        planner = Mock(side_effect=[(15, 6), (7, 1), (7, 1)])
        policy = Policies(run_revision_probes=run, plan_revision_probes=planner)
        self.assertIn("不够重试", play(policy, "checkpoint-replan-timeout")[0])
        planner.assert_not_called()
        self.assertIn("首错下标为 6", play(policy, "checkpoint-replan-flow")[0])
        self.assertEqual([c.args for c in planner.call_args_list],
                         [(tuple(range(1, 8)), 4), ((7,), 3), ((7,), 2)])

    def test_replan_rejects_unverified_failure(self):
        policy = Policies(run_revision_probes=Mock(return_value=(6, 6, 13)))
        with self.assertRaisesRegex(ValueError, "超时应计费"):
            play(policy, "checkpoint-replan-timeout")

    def test_minimax_compares_plan_with_actual_writes(self):
        def probe(db, size, write):
            self.assertEqual(size, 7)
            for length in (4, 6, 7):
                db.execute("SAVEPOINT sample")
                write(length)
                self.assertEqual(db.execute("SELECT count(*) FROM applied_rows").fetchone(), (length,))
                db.execute("ROLLBACK TO sample")
                db.execute("RELEASE sample")

        costs = tuple(range(1, 8))
        plan = Mock(side_effect=[(17, 4), (15, 6)])
        policy = Policies(plan_revision_probes=plan, probe_revision_batch=probe)
        line = play(policy, "checkpoint-minimax-flow")[0]
        self.assertIn("[4, 6, 7]", line)
        self.assertIn("花费 17", line)
        self.assertEqual([call.args for call in plan.call_args_list], [(costs, 3), (costs, 4)])

    def test_minimax_rejects_unchanged_strategy(self):
        plan = Mock(return_value=(17, 4))
        with self.assertRaisesRegex(ValueError, "最坏累计费用"):
            play(Policies(plan_revision_probes=plan), "checkpoint-minimax-plan")
        plan = Mock(side_effect=[(17, 4), (15, 6)])
        self.assertIn("首轮试写 6 行", play(Policies(plan_revision_probes=plan), "checkpoint-minimax-plan")[0])

    def test_probe_distinguishes_duplicate_and_gap(self):
        def fixture(db):
            db.execute("""CREATE TRIGGER sample AFTER INSERT ON applied_rows BEGIN
                SELECT CASE WHEN NEW.pos = 4 THEN RAISE(ABORT, 'gap') END;
                UPDATE revision_progress SET next_pos = NEW.pos + 1;
                INSERT OR REPLACE INTO review_counts VALUES (9, NEW.pos + 1);
            END""")

        def probe(db, size, write):
            self.assertEqual(size, 5)
            db.execute("SAVEPOINT sample")
            with self.assertRaises(sqlite3.IntegrityError):
                write(expected + 1)
            db.execute("ROLLBACK TO sample")
            write(expected)
            db.execute("ROLLBACK TO sample")
            db.execute("RELEASE sample")
            return expected

        policy = Policies(probe_revision_batch=probe, install_revision_trigger=fixture)
        expected = 3
        self.assertIn("首错下标 3", play(policy, "checkpoint-probe-duplicate")[0])
        expected = 2
        self.assertIn("首错下标 2", play(policy, "checkpoint-probe-flow")[0])

    def test_probe_rejects_dirty_retry(self):
        def dirty(db, size, write):
            with self.assertRaises(sqlite3.IntegrityError):
                write(4)
            write(2)

        with self.assertRaisesRegex(ValueError, "撤销上次"):
            play(Policies(probe_revision_batch=dirty), "checkpoint-probe-duplicate")

    def test_trigger_scenes_check_statement_boundaries(self):
        def fixture(db):
            self.assertTrue(db.in_transaction)
            # 仅模拟本场景中固定的四个位置，独立验收由题卡负责。
            db.execute("""CREATE TRIGGER fixture AFTER INSERT ON applied_rows BEGIN
                SELECT CASE WHEN NEW.pos = 3 THEN RAISE(ABORT, 'gap') END;
                UPDATE revision_progress SET next_pos = NEW.pos + 1;
                INSERT OR REPLACE INTO review_counts VALUES (NEW.version,
                    CASE WHEN NEW.pos = 1 THEN 2 ELSE 1 END);
            END""")

        resume = Mock(return_value=iter(((1, (9, 8), True),)))
        policy = Policies(install_revision_trigger=fixture, resume_revision=resume)
        self.assertIn("撤销", play(policy, "checkpoint-trigger-abort")[0])
        resume.assert_not_called()
        self.assertIn("复核两次", play(policy, "checkpoint-trigger-flow")[0])
        revision, saved, chunks = resume.call_args.args
        self.assertEqual((revision, saved, tuple(chunks)), (6, (9,), ((6, (9, 9, 8), True),)))

    def test_trigger_rejects_implicit_commit(self):
        policy = Policies(install_revision_trigger=lambda db: db.commit())
        with self.assertRaisesRegex(ValueError, "调用方事务"):
            play(policy, "checkpoint-trigger-abort")

    def test_rechunk_resumes_inside_new_block(self):
        def split(rows, limit):
            self.assertEqual(limit, 3)
            self.assertEqual(tuple(rows), ((6, 8), (6, 9), (6, 9), (6, 10), (11, 7)))
            return iter(((6, (8, 9, 9), False), (6, (10,), True), (11, (7,), True)))

        def resume(revision, saved, chunks):
            self.assertEqual((revision, saved), (6, (8, 9)))
            self.assertEqual(next(chunks), (6, (8, 9, 9), False))
            self.assertEqual(next(chunks), (6, (10,), True))
            return iter(((2, (9,), False), (3, (10,), True)))

        policy = Policies(chunk_revisions=split, resume_revision=resume)
        self.assertIn("偏移 2", play(policy, "checkpoint-rechunk-flow")[0])
        policy = Policies(chunk_revisions=split, resume_revision=lambda *args: iter(((3, (10,), True),)))
        with self.assertRaisesRegex(ValueError, "第二次"):
            play(policy, "checkpoint-rechunk-flow")

    def test_rechunk_only_seals_completed_rows(self):
        resume = Mock(return_value=iter(((4, (), True),)))
        self.assertIn("补记", play(Policies(resume_revision=resume), "checkpoint-rechunk-seal")[0])
        revision, saved, chunks = resume.call_args.args
        self.assertEqual((revision, saved), (6, (8, 9, 9, 10)))
        self.assertEqual(tuple(chunks), ((6, (8, 9, 9), False), (6, (10,), True)))

    def test_chunk_flow_reads_tail_on_demand(self):
        def chunk(cursor, limit):
            self.assertEqual(limit, 2)
            self.assertEqual(cursor.fetchmany(3), [(6, 8), (6, 9), (6, 10)])
            yield 6, (8, 9), False
            self.assertTrue(trace.called)
            yield 6, (10,), True
            self.assertEqual(cursor.fetchone(), (11, 7))
            yield 11, (7,), True

        def review(reviewed, floor, head, changes):
            self.assertEqual((reviewed, floor, head), ({10: 3, 7: 11}, 3, 11))
            self.assertEqual(tuple(changes), ((6, 8), (6, 9), (6, 10), (11, 7)))
            return ((7, "keep"), (10, "changed"))

        trace = Mock(side_effect=review)
        policy = Policies(chunk_revisions=chunk, trace_choice_history=trace)
        self.assertIn("仍为 3", play(policy, "checkpoint-chunk-stop")[0])
        trace.assert_not_called()
        self.assertIn("需要重审", play(policy, "checkpoint-chunk-flow")[0])
        trace.assert_called_once()

    def test_chunk_stop_rejects_eager_read(self):
        def eager(cursor, limit):
            cursor.fetchall()
            yield 6, (8, 9), False

        with self.assertRaisesRegex(ValueError, "预读"):
            play(Policies(chunk_revisions=eager), "checkpoint-chunk-stop")

    def test_revision_pages_use_fresh_snapshots(self):
        first = ((6, 8), (6, 9), (6, 10))
        second = ((11, 7),)

        def page(db, cursor, head, limit):
            self.assertTrue(db.in_transaction)
            self.assertEqual((head, limit), (13, 1))
            self.assertEqual(db.execute("SELECT floor FROM history_meta").fetchone(), (cursor,))
            self.assertEqual(db.execute("SELECT count(*) FROM history_changes").fetchone(), (6,))
            return (3, 6, first) if cursor == 3 else (6, 13, second)

        def scan(start, head, read):
            a = read(start, head)
            b = read(a[1], head)
            return a[0], a[2] + b[2]

        policy = Policies(read_revision_page=page, read_history_suffix=scan)
        self.assertIn("三行", play(policy, "checkpoint-revision-group")[0])
        self.assertIn("四行", play(policy, "checkpoint-revision-flow")[0])

    def test_revision_rejects_split_group(self):
        page = Mock(return_value=(3, 6, ((6, 8), (6, 9))))
        with self.assertRaisesRegex(ValueError, "完整修订"):
            play(Policies(read_revision_page=page), "checkpoint-revision-group")

    def test_suffix_passes_only_contiguous_history(self):
        def scan(start, head, read):
            self.assertEqual((start, head), (4, 16))
            self.assertEqual(read(start, head), (4, 8, ((7, 8),)))
            self.assertEqual(read(8, head), (10, 13, ((12, 9),)))
            self.assertEqual(read(13, head), (13, 16, ()))
            return 10, ((12, 9),)

        trace = Mock(return_value=((8, "unknown"), (9, "changed"), (10, "keep")))
        policy = Policies(read_history_suffix=scan, trace_choice_history=trace)
        self.assertIn("末页", play(policy, "checkpoint-suffix-gap")[0])
        trace.assert_not_called()
        self.assertIn("只有 10", play(policy, "checkpoint-suffix-flow")[0])
        trace.assert_called_once()
        reviewed, floor, head, rows = trace.call_args.args
        self.assertEqual((reviewed, floor, head), ({8: 9, 9: 10, 10: 10}, 10, 16))
        self.assertIs(iter(rows), rows)
        self.assertEqual(tuple(rows), ((12, 9),))

    def test_suffix_rejects_incomplete_scan_before_review(self):
        trace = Mock()
        policy = Policies(read_history_suffix=Mock(return_value=(10, ((12, 9),))),
                          trace_choice_history=trace)
        with self.assertRaisesRegex(ValueError, "覆盖范围"):
            play(policy, "checkpoint-suffix-flow")
        trace.assert_not_called()

    def test_history_checks_only_content_matches(self):
        kept = {v: (("legacy",), ("drift",), (), "current") for v in (8, 9, 10)}
        validate = Mock(return_value=(kept, (11,), (11,)))
        trace = Mock(return_value=((8, "changed"), (9, "unknown"), (10, "keep")))
        policy = Policies(revalidate_audit_choices=validate, trace_choice_history=trace)
        self.assertIn("只有凭证 10", play(policy, "checkpoint-history-flow")[-1])
        validate.assert_called_once()
        self.assertEqual(validate.call_args.args[1][-1], (11, "pending"))
        trace.assert_called_once()
        reviewed, floor, head, changes = trace.call_args.args
        self.assertEqual((reviewed, floor, head), ({8: 12, 9: 7, 10: 10}, 10, 16))
        self.assertIs(iter(changes), changes)
        self.assertEqual(tuple(changes), ((15, 8), (10, 10), (13, 8), (16, 11), (17, 10)))

    def test_history_rejects_reuse_after_compaction(self):
        self.assertIn("删除", play(Policies(), "checkpoint-history-demo")[0])
        trace = Mock(return_value=((8, "changed"), (9, "keep"), (10, "keep")))
        with self.assertRaisesRegex(ValueError, "缺失历史"):
            play(Policies(trace_choice_history=trace), "checkpoint-history-trim")

    def test_choices_distinguish_changed_and_resolved_conflicts(self):
        base = ((8, "legacy"), (9, "pending"))
        proposal = ((9, "drift"),)
        changed = ((8, "drift"), (9, "orphan"))
        resolved = ((8, "drift"), (9, "drift"))
        merge = Mock(side_effect=[("conflict", changed, (8, 9)), ("conflict", resolved, (8,))])
        kept = {8: (("legacy",), ("drift",), (), "proposal")}
        saved = {**kept, 9: (("pending",), ("legacy",), ("drift",), "proposal")}
        validate = Mock(side_effect=[(kept, (9,), (9,)), (kept, (), (9,))])
        policy = Policies(merge_audit_drafts=merge, revalidate_audit_choices=validate)
        self.assertIn("重新送审", play(policy, "checkpoint-choice-flow")[-1])
        self.assertEqual([call.args for call in merge.call_args_list],
                         [(base, changed, proposal), (base, resolved, proposal)])
        self.assertEqual([call.args for call in validate.call_args_list], [
            (base, changed, proposal, (8, 9), saved), (base, resolved, proposal, (8,), saved)])

    def test_choices_reject_silent_retirement_of_active_conflict(self):
        self.assertIn("裁决", play(Policies(), "checkpoint-choice-demo")[-1])
        kept = {8: (("legacy",), ("drift",), (), "proposal")}
        validate = Mock(return_value=(kept, (), (9,)))
        with self.assertRaisesRegex(ValueError, "重新审阅"):
            play(Policies(revalidate_audit_choices=validate), "checkpoint-choice-stale")
        validate.assert_called_once()

    def test_merge_only_reviews_successful_draft_against_latest_evidence(self):
        base = ((8, "legacy"), (9, "pending"))
        current = ((8, "drift"), (9, "pending"))
        added = ((10, "orphan"),)
        merge = Mock(side_effect=[("conflict", current, (8,)), ("merged", current + added, ())])
        compare = Mock(return_value=((9, "extra"),))
        policy = Policies(merge_audit_drafts=merge, compare_audit_findings=compare)
        self.assertIn("暂缓交付", play(policy, "checkpoint-merge-flow")[-1])
        self.assertEqual([call.args for call in merge.call_args_list],
                         [(base, current, base[1:] + added), (base, current, base + added)])
        compare.assert_called_once()
        evidence, findings = compare.call_args.args
        self.assertEqual(tuple(evidence), ((8, "drift"), (9, "verified"), (10, "orphan")))
        self.assertEqual(tuple(findings), current + added)

    def test_merge_rejects_partial_changes_on_conflict(self):
        self.assertIn("冲突", play(Policies(), "checkpoint-merge-demo")[-1])
        partial = ((8, "drift"), (9, "pending"), (10, "orphan"))
        merge = Mock(return_value=("conflict", partial, (8,)))
        with self.assertRaisesRegex(ValueError, "完整当前稿"):
            play(Policies(merge_audit_drafts=merge), "checkpoint-merge-conflict")
        merge.assert_called_once()

    def test_rebase_compares_both_drafts_against_new_evidence(self):
        old = ((7, "legacy"), (8, "pending"), (9, "verified"))
        new = (*old[:2], (9, "mismatch"))
        cached, delta = ((8, "missing"),), ((9, "missing"),)
        compare = Mock(return_value=delta)
        review = Mock(return_value=("partial", old[:2], (9,)))

        def scripted(previous, current, draft, errors, refresh):
            self.assertEqual((previous, current, draft, errors), (old, new, old[:1], cached))
            self.assertEqual(refresh(iter(new[2:]), iter(())), delta)
            return cached + delta

        policy = Policies(rebase_audit_diffs=scripted, compare_audit_findings=compare,
                          review_audit_revision=review)
        self.assertIn("部分修复", play(policy, "checkpoint-rebase-flow")[-1])
        self.assertEqual([(tuple(a), tuple(b)) for a, b in (call.args for call in compare.call_args_list)],
                         [(new[2:], ()), (new, old[:2])])
        review.assert_called_once_with(old[:1], old[:2], cached + delta, delta)

    def test_rebase_rejects_stale_baseline(self):
        self.assertIn("旧差异", play(Policies(), "checkpoint-rebase-demo")[-1])
        policy = Policies(rebase_audit_diffs=Mock(return_value=((8, "missing"),)))
        with self.assertRaisesRegex(ValueError, "重算"):
            play(policy, "checkpoint-rebase-refresh")

    def test_review_keeps_original_until_a_safe_revision(self):
        evidence = ((8, "legacy"), (9, "drift"), (10, "pending"))
        original = ((8, "legacy"), (9, "pending"))
        before = ((9, "changed"), (10, "missing"))
        missing = ((10, "missing"),)
        compare = Mock(side_effect=[before, ((8, "missing"),), missing, ()])
        review = Mock(side_effect=[("regressed", original, (9, 10)),
                                   ("partial", evidence[:2], (10,)), ("ready", evidence, ())])
        policy = Policies(compare_audit_findings=compare, review_audit_revision=review)
        self.assertIn("只反馈 10", play(policy, "checkpoint-review-flow")[-1])
        self.assertEqual([tuple(call.args[0]) for call in compare.call_args_list], [evidence] * 4)
        self.assertEqual([tuple(call.args[1]) for call in compare.call_args_list],
                         [original, evidence[1:], evidence[:2], evidence])
        self.assertEqual([call.args for call in review.call_args_list], [
            (original, evidence[1:], before, ((8, "missing"),)),
            (original, evidence[:2], before, missing),
            (evidence[:2], evidence, missing, ())])

    def test_review_rejects_lower_count_with_new_omission(self):
        self.assertIn("错误数", play(Policies(), "checkpoint-review-demo")[-1])
        review = Mock(return_value=("partial", ((9, "drift"), (10, "pending")), (8,)))
        with self.assertRaisesRegex(ValueError, "退步"):
            play(Policies(review_audit_revision=review), "checkpoint-review-regression")
        review.assert_called_once()

    def test_repair_checks_against_evidence_even_after_parse_success(self):
        parsed = ((8, "legacy"), (9, "pending"))
        parse = Mock(side_effect=[("revision", 1, ()), ("revision", 2, ()), ("ok", None, parsed)])
        compare = Mock(return_value=((9, "changed"),))

        def scripted(generate, validate, retries):
            self.assertEqual(retries, 2)
            for hint in (None, ("revision", 1), ("revision", 2)):
                result = validate(generate(hint))
            return "parsed", 3, result[2]

        policy = Policies(repair_audit_findings=scripted, parse_audit_findings=parse,
                          compare_audit_findings=compare)
        self.assertIn("暂缓交付", play(policy, "checkpoint-repair-flow")[-1])
        self.assertEqual([call.args[1:] for call in parse.call_args_list], [(9, 2)] * 3)
        compare.assert_called_once()
        evidence, findings = compare.call_args.args
        self.assertEqual(tuple(evidence), ((8, "legacy"), (9, "drift")))
        self.assertEqual(tuple(findings), parsed)

    def test_repair_rejects_early_cycle_detection(self):
        self.assertIn("上一轮", play(Policies(), "checkpoint-repair-demo")[-1])
        policy = Policies(repair_audit_findings=Mock(return_value=("cycle", 2, ())))
        with self.assertRaisesRegex(ValueError, "循环"):
            play(policy, "checkpoint-repair-cycle")

    def test_parse_passes_only_valid_unmodified_rows_to_comparison(self):
        draft = ((8, "legacy"), (8, "drift"), (9, "drift"))
        parse = Mock(side_effect=[("revision", 2, ()), ("order", 2, ()), ("shape", 2, ()),
                                  ("ok", None, draft)])
        compare = Mock(return_value=((8, "duplicate"),))
        policy = Policies(parse_audit_findings=parse, compare_audit_findings=compare)
        self.assertIn("版本 8 重复", play(policy, "checkpoint-parse-flow")[-1])
        self.assertEqual([call.args[1:] for call in parse.call_args_list], [(9, 3)] * 4)
        self.assertIs(json.loads(parse.call_args_list[0].args[0])[1][0], True)
        compare.assert_called_once()
        evidence, findings = compare.call_args.args
        self.assertEqual(tuple(evidence), ((8, "legacy"), (9, "drift")))
        self.assertEqual(tuple(findings), draft)

    def test_parse_rejects_returning_partial_findings(self):
        self.assertIn("重复", play(Policies(), "checkpoint-parse-demo")[-1])
        parse = Mock(return_value=("revision", 2, ((8, "legacy"),)))
        with self.assertRaisesRegex(ValueError, "前缀"):
            play(Policies(parse_audit_findings=parse), "checkpoint-parse-errors")
        parse.assert_called_once()

    def test_findings_detect_omission_even_after_full_consumption(self):
        rows = ((7, "verified"), (8, "legacy"), (9, "mismatch"))
        drafts = []

        def consume(high, stream, generate):
            self.assertEqual(tuple(stream), tuple(map(audit_line, rows)))
            return generate(high, iter(rows))

        outcomes = iter([((9, "missing"), (10, "extra")), ((8, "changed"), (9, "duplicate")), ()])

        def compare(evidence, findings):
            self.assertIs(iter(evidence), evidence)
            self.assertIs(iter(findings), findings)
            self.assertEqual(tuple(evidence), rows)
            drafts.append(tuple(findings))
            return next(outcomes)

        policy = Policies(require_audit_consumption=consume, compare_audit_findings=compare)
        self.assertIn("第三稿", play(policy, "checkpoint-findings-flow")[-1])
        self.assertEqual(drafts, [((8, "legacy"), (10, "mismatch")),
                                  ((8, "drift"), (9, "mismatch"), (9, "mismatch")), rows[1:]])

    def test_findings_reject_count_only_check(self):
        self.assertIn("总数", play(Policies(), "checkpoint-findings-demo")[-1])
        compare = Mock(return_value=())
        with self.assertRaisesRegex(ValueError, "数量相同"):
            play(Policies(compare_audit_findings=compare), "checkpoint-findings-diff")
        compare.assert_called_once()

    def test_consumption_flow_compares_short_and_exact_reads(self):
        streams = []

        def spool(source, memory, limit, factory, render):
            with factory(memory) as stream:
                streams.append(stream)
                with source as (high, rows):
                    stream.writelines(map(audit_line, rows))
                stream.seek(0)
                return "ready", render(high, stream)

        def scripted(high, stream, generate):
            self.assertEqual(high, 9)
            data = tuple(stream)
            self.assertEqual(data[:2], (audit_line((7, "verified")), audit_line((8, "verified"))))
            text = generate(high, iter(((7, "verified"), (8, "verified"))))
            if len(streams) == 1:
                self.assertEqual(data[2:], (audit_line((9, "mismatch")),))
                raise IncompleteAudit()
            self.assertEqual(len(data), 2)
            return text

        policy = Policies(spool_audit_report=spool, require_audit_consumption=scripted)
        self.assertIn("恰好读完", play(policy, "checkpoint-consume-flow")[-1])
        self.assertEqual([stream.closed for stream in streams], [True, True])

    def test_consumption_rejects_ignored_tail(self):
        self.assertIn("错配", play(Policies(), "checkpoint-consume-demo")[0])
        policy = Policies(require_audit_consumption=Mock(return_value="前两条凭证已核实"))
        with self.assertRaisesRegex(ValueError, "第三行"):
            play(policy, "checkpoint-consume-short")

    def test_spool_flow_uses_two_pages_and_closes_before_render(self):
        @contextmanager
        def view(db):
            db.execute("BEGIN")
            try:
                yield 9
            finally:
                db.rollback()

        def scripted(source, memory, limit, factory, render):
            with factory(memory) as stream:
                with source as (_, rows):
                    self.assertEqual(tuple(rows), ((8, "pending"), (9, "pending")))
                    stream.write(audit_line((8, "pending")))
                    if limit < len(audit_line((8, "pending")) + audit_line((9, "pending"))):
                        return "overflow", None
                    stream.write(audit_line((9, "pending")))
                stream.seek(0)
                return "ready", render(9, stream)

        audit = Mock(side_effect=[((8, "pending"),), ((9, "pending"),)] * 2)
        policy = Policies(grant_audit_view=view, audit_grant_evidence=audit, spool_audit_report=scripted)
        self.assertIn("临时流已关闭", play(policy, "checkpoint-spool-flow")[-1])
        self.assertEqual([call.args[1:] for call in audit.call_args_list], [(0, 8), (8, 9)] * 2)

    def test_spool_rejects_truncated_report(self):
        self.assertIn("字节", play(Policies(), "checkpoint-spool-demo")[0])
        policy = Policies(spool_audit_report=Mock(return_value=("ready", "一条待确认")))
        with self.assertRaisesRegex(ValueError, "完整暂存"):
            play(policy, "checkpoint-spool-limit")

    def test_detach_flow_preserves_snapshot_while_live_evidence_changes(self):
        @contextmanager
        def view(db):
            db.execute("BEGIN")
            try:
                yield db.execute("SELECT revision FROM bucket").fetchone()[0]
            finally:
                db.rollback()

        reads = []

        def audit(db, lo, hi):
            reads.append((db.in_transaction, lo, hi))
            proof = db.execute("SELECT receipt FROM grant_proofs WHERE revision=?", (hi,)).fetchone()
            return ((hi, "verified" if proof else "pending"),)

        def scripted(source, limit, render):
            with source as (high, stream):
                self.assertEqual(tuple(stream), ((8, "pending"), (9, "pending")))
            if limit == 1:
                return "overflow", None
            return "ready", render(high, ((8, "pending"), (9, "pending")))

        policy = Policies(grant_audit_view=view, audit_grant_evidence=audit, detach_audit_report=scripted)
        self.assertIn("释放快照", play(policy, "checkpoint-detach-flow")[-1])
        self.assertEqual(reads, [(True, 0, 8), (True, 8, 9)] * 2 + [(False, 8, 9)])

    def test_detach_rejects_render_inside_snapshot(self):
        self.assertIn("缓存", play(Policies(), "checkpoint-detach-demo")[-1])

        def early(source, limit, render):
            with source as (high, stream):
                return "ready", render(high, tuple(stream))

        with self.assertRaisesRegex(ValueError, "释放读快照"):
            play(Policies(detach_audit_report=early), "checkpoint-detach-limit")

    def test_pressure_observes_wal_backlog_until_reader_exits(self):
        @contextmanager
        def fixed_view(db):
            db.execute("BEGIN")
            try:
                yield db.execute("SELECT revision FROM bucket").fetchone()[0]
            finally:
                db.rollback()

        gate = Mock(side_effect=[("admit", False, 1), ("pause", True, 2), ("admit", False, 0)])
        policy = Policies(grant_audit_view=fixed_view, gate_audit_pressure=gate)
        trace = play(policy, "checkpoint-pressure-flow")
        self.assertIn("pause", trace[1])
        observed = []
        for call in gate.call_args_list:
            paused, (busy, total, copied), low, high = call.args
            self.assertEqual((busy, low, high), (0, 0, 2))
            observed.append((paused, total - copied))
        self.assertEqual(observed, [(False, 1), (False, 2), (True, 0)])

    def test_pressure_rejects_resuming_on_missing_sample(self):
        self.assertIn("释放后", play(Policies(), "checkpoint-pressure-demo")[0])
        gate = Mock(side_effect=[("admit", False, 1), ("pause", True, 2), ("defer", False, None)])
        with self.assertRaisesRegex(ValueError, "缺测"):
            play(Policies(gate_audit_pressure=gate), "checkpoint-pressure-band")

    def test_view_flow_keeps_first_snapshot_until_next_round(self):
        @contextmanager
        def fixed_view(reader):
            reader.execute("BEGIN")
            try:
                yield 9
            finally:
                reader.rollback()

        pages = []

        def audit(db, after, ceiling):
            self.assertEqual(db.execute("PRAGMA journal_mode").fetchone(), ("wal",))
            rows = tuple(db.execute("SELECT * FROM grant_proofs"))
            pages.append((after, ceiling, rows))
            return ((ceiling, "verified" if rows else "pending"),)

        policy = Policies(grant_audit_view=fixed_view, audit_grant_evidence=audit)
        self.assertIn("verified", play(policy, "checkpoint-view-flow")[-1])
        self.assertEqual(pages, [(0, 8, ()), (8, 9, ()), (8, 9, ((9, "w", 1, "r9"),))])

    def test_view_rejects_fixed_ceiling_without_read_transaction(self):
        self.assertIn("上界", play(Policies(), "checkpoint-view-demo")[-1])

        @contextmanager
        def ceiling_only(reader):
            yield 9

        with self.assertRaisesRegex(ValueError, "第二页"):
            play(Policies(grant_audit_view=ceiling_only), "checkpoint-view-pages")

    def test_audit_observes_confirmed_then_mismatched_replica(self):
        observations = []
        outcomes = iter(("pending", "verified", "mismatch"))

        def audit(db, after, ceiling):
            self.assertEqual((after, ceiling), (6, 9))
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            observations.append(tuple(db.execute("SELECT * FROM grant_acks ORDER BY revision, replica")))
            return ((7, "orphan"), (8, "legacy"), (9, next(outcomes)))

        def ack(db, grant, owner, generation, receipt, now):
            self.assertTrue(db.in_transaction)
            self.assertEqual((grant, owner, generation, receipt, now), ((9, "A"), "w", 1, "r9", 15))
            db.execute("INSERT INTO grant_acks VALUES (9, 'A')")
            db.execute("INSERT INTO grant_proofs VALUES (9, 'w', 1, 'r9')")
            return "accepted"

        policy = Policies(audit_grant_evidence=audit, acknowledge_grant=ack)
        self.assertIn("mismatch", play(policy, "checkpoint-audit-flow")[-1])
        self.assertEqual(observations, [((8, "B"),), ((8, "B"), (9, "A")),
                                        ((8, "B"), (9, "A"), (9, "B"))])

    def test_audit_rejects_omitted_orphan(self):
        self.assertIn("主凭证", play(Policies(), "checkpoint-audit-demo")[0])
        audit = Mock(return_value=((8, "legacy"), (9, "pending")))
        with self.assertRaisesRegex(ValueError, "领取记录"):
            play(Policies(audit_grant_evidence=audit), "checkpoint-audit-gaps")

    def test_ack_flow_only_removes_grant_after_current_owner_confirms(self):
        def ack(db, grant, owner, generation, code, now):
            self.assertTrue(db.in_transaction)
            if now == 17:
                db.execute("INSERT INTO grant_acks VALUES (?, ?)", grant)
                db.execute("INSERT INTO grant_proofs VALUES (?, ?, ?, ?)", (grant[0], owner, generation, code))
            return {16: "fenced", 17: "accepted", 21: "duplicate", 22: "conflict"}[now]

        claim = Mock(side_effect=[(1, 15), (2, 20)])
        scan = Mock(side_effect=[(((8, "B"),), None)] + [((), None)] * 3)
        confirm = Mock(side_effect=ack)
        policy = Policies(claim_pending_grant=claim, scan_pending_grants=scan, acknowledge_grant=confirm)
        self.assertIn("第 2 代", play(policy, "checkpoint-ack-flow")[-1])
        self.assertEqual([call.args[2:] for call in claim.call_args_list], [("worker", 10, 5), ("worker", 15, 5)])
        self.assertEqual([call.args[3:] for call in confirm.call_args_list], [
            (1, "old", 16), (2, "new", 17), (2, "new", 21), (1, "old", 22)])
        self.assertEqual(scan.call_count, 4)

    def test_ack_rejects_same_name_old_generation(self):
        self.assertIn("接管", play(Policies(), "checkpoint-ack-demo")[0])
        policy = Policies(acknowledge_grant=Mock(return_value="accepted"))
        with self.assertRaisesRegex(ValueError, "领取代号"):
            play(policy, "checkpoint-ack-late")

    def test_claim_rechecks_after_both_readers_scan(self):
        scan = Mock(return_value=(((8, "B"),), None))
        attempts = []

        def scripted(db, grant, owner, now, ttl):
            self.assertTrue(db.in_transaction)
            self.assertEqual((grant, ttl), ((8, "B"), 5))
            attempts.append((owner, now, db.execute("SELECT count(*) FROM grant_acks").fetchone()[0]))
            if now == 10:
                db.execute("INSERT INTO grant_claims VALUES (8, '甲', 1, 15)")
                return 1, 15
            if now == 15:
                db.execute("UPDATE grant_claims SET owner='乙', generation=2, expires=20")
                return 2, 20
            return None

        policy = Policies(scan_pending_grants=scan, claim_pending_grant=scripted)
        self.assertIn("接管", play(policy, "checkpoint-claim-flow")[-1])
        self.assertEqual(scan.call_count, 2)
        self.assertIsNot(scan.call_args_list[0].args[0], scan.call_args_list[1].args[0])
        self.assertEqual(attempts, [("甲", 10, 0), ("乙", 14, 0), ("乙", 15, 0), ("甲", 20, 1)])

    def test_claim_rejects_early_takeover(self):
        self.assertIn("接管", play(Policies(), "checkpoint-claim-demo")[-1])
        claim = Mock(side_effect=[(1, 15), (2, 19)])
        with self.assertRaisesRegex(ValueError, "租约边界"):
            play(Policies(claim_pending_grant=claim), "checkpoint-claim-expiry")

    def test_scan_keeps_ceiling_while_pending_rows_change(self):
        def finish(db, retries, pause):
            pause(1)
            db.commit()
            return "committed"

        pages = iter([(((8, "B"),), 8), (((9, "A"),), None), (((9, "A"), (10, "C")), None)])
        observations = []

        def scan(db, after, ceiling, limit):
            versions = tuple(row[0] for row in db.execute("SELECT revision FROM grants ORDER BY revision"))
            acks = tuple(db.execute("SELECT * FROM grant_acks"))
            observations.append((after, ceiling, limit, versions, acks))
            return next(pages)

        policy = Policies(finish_restore_grant=finish, scan_pending_grants=scan)
        self.assertIn("9、10", play(policy, "checkpoint-scan-flow")[-1])
        self.assertEqual(observations, [
            (0, 9, 1, (8, 9), ()),
            (8, 9, 1, (8, 9, 10), ((8, "B"),)),
            (0, 10, 2, (8, 9, 10), ((8, "B"),))])

    def test_scan_rejects_skipping_after_ack(self):
        self.assertIn("跳过", play(Policies(), "checkpoint-scan-demo")[-1])
        scan = Mock(side_effect=[(((8, "B"),), 8), ((), None)])
        with self.assertRaisesRegex(ValueError, "漏读"):
            play(Policies(scan_pending_grants=scan), "checkpoint-scan-pages")

    def test_finish_retries_real_commit_after_reader_leaves(self):
        def seed(db, revision, replica, payload):
            self.assertEqual((revision, replica, payload), (7, "B", "state-8"))
            with db:
                db.execute("UPDATE bucket SET revision=8, payload='state-8'")
                db.execute("INSERT INTO grants VALUES (8, 'B')")
            return "granted"

        def finish(db, retries, pause):
            self.assertEqual(retries, 1)
            with self.assertRaises(sqlite3.OperationalError) as caught:
                db.commit()
            self.assertEqual(caught.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
            self.assertTrue(db.in_transaction)
            pause(1)
            db.commit()
            return "committed"

        policy = Policies(commit_restore_grant=seed, finish_restore_grant=finish)
        self.assertIn("版本 9", play(policy, "checkpoint-finish-flow")[-1])

    def test_finish_rejects_success_with_open_transaction(self):
        self.assertIn("SQLITE_BUSY", play(Policies(), "checkpoint-finish-demo")[0])
        policy = Policies(finish_restore_grant=Mock(return_value="committed"))
        with self.assertRaisesRegex(ValueError, "重试提交"):
            play(policy, "checkpoint-finish-lock")

    def test_grant_flow_contends_on_real_sqlite_lock(self):
        share = Mock(return_value=("B", (("A", 2),), "A", ("ready", (0, 0, 0), None)))
        outcomes = iter(("busy", "granted", "stale"))

        def scripted(db, revision, replica, payload):
            self.assertEqual((revision, replica), (7, "B"))
            self.assertEqual(json.loads(payload), [[["A", 2]], "A", [0, 0, 0]])
            outcome = next(outcomes)
            if outcome == "busy":
                with self.assertRaises(sqlite3.OperationalError) as caught:
                    db.execute("BEGIN IMMEDIATE")
                self.assertEqual(caught.exception.sqlite_errorcode, sqlite3.SQLITE_BUSY)
            elif outcome == "granted":
                with db:
                    db.execute("UPDATE bucket SET revision=8, payload=?", (payload,))
                    db.execute("INSERT INTO grants VALUES (8, 'B')")
            return outcome

        policy = Policies(share_restore_credit=share, commit_restore_grant=scripted)
        self.assertIn("一张凭证", play(policy, "checkpoint-grant-flow")[-1])
        self.assertEqual(share.call_args.args[:2], ((("A", 2), ("B", 1)), None))

    def test_grant_rejects_confusing_lock_with_version_change(self):
        self.assertIn("写锁", play(Policies(), "checkpoint-grant-demo")[0])
        with self.assertRaisesRegex(ValueError, "锁被占用"):
            play(Policies(commit_restore_grant=Mock(return_value="stale")), "checkpoint-grant-race")

    def test_shared_credit_trials_use_one_snapshot_per_round(self):
        a, b, c = ("A", 2), ("B", 1), ("C", 1)

        def scripted(queue, protected, probe):
            head = probe(2)
            if queue == (a, b, c):
                return "B", (a, c), "A", probe(1)
            self.assertEqual((queue, protected), ((a, c), "A"))
            return decisions.pop(0) + (head,)

        decisions = [(None, (a, c), "A"), ("A", (c,), None)]
        schedule = Mock(side_effect=[("wait", (0, 1, 0), 5), ("ready", (0, 0, 0), None),
                                     ("wait", (5, 1, 0), 10), ("ready", (10, 0, 0), None)])
        policy = Policies(share_restore_credit=scripted, schedule_restore_credit=schedule)
        self.assertIn("放行 A", play(policy, "checkpoint-share-flow")[-1])
        self.assertEqual([call.args for call in schedule.call_args_list], [
            ((0, 1, 0), 0, 5, 2, 2), ((0, 1, 0), 0, 5, 2, 1),
            ((0, 0, 0), 5, 5, 2, 2), ((5, 1, 0), 10, 5, 2, 2)])

    def test_shared_credit_rejects_second_bypass(self):
        self.assertIn("令牌", play(Policies(), "checkpoint-share-demo")[0])
        a, c = ("A", 2), ("C", 1)
        share = Mock(side_effect=[("B", (a, c), "A", ("ready", (0, 0, 0), None)),
                                  ("C", (a,), "A", ("ready", (5, 0, 0), None))])
        with self.assertRaisesRegex(ValueError, "队首保护"):
            play(Policies(share_restore_credit=share), "checkpoint-share-queue")

    def test_credit_accumulates_before_requesting_both_channels(self):
        schedule = Mock(side_effect=[("blocked", (6, 1, 0), None), ("wait", (3, 0, 3), 10),
                                     ("wait", (6, 1, 1), 10), ("ready", (10, 0, 0), None)])
        tail, gap = ((12, 13),), ((11, 11),)
        plan = Mock(return_value=(tail, tail, gap, gap))
        advance = Mock(return_value=(13, (), ()))
        policy = Policies(schedule_restore_credit=schedule, plan_restore_refill=plan,
                          advance_restore_watermark=advance)
        trace = play(policy, "checkpoint-credit-flow")
        self.assertIn("可查到 13", trace[-1])
        self.assertEqual([call.args for call in schedule.call_args_list], [
            ((0, 0, 0), 6, 5, 1, 2), ((0, 0, 0), 3, 5, 2, 2),
            ((3, 0, 3), 6, 5, 2, 2), ((6, 1, 1), 10, 5, 2, 2)])
        plan.assert_called_once_with(10, tail, tail, 3, 2)
        advance.assert_called_once_with(10, tail + gap, tail + gap)

    def test_credit_rejects_perpetual_retry_when_capacity_is_too_small(self):
        self.assertIn("空桶", play(Policies(), "checkpoint-credit-demo")[0])
        schedule = Mock(return_value=("wait", (6, 1, 0), 11))
        with self.assertRaisesRegex(ValueError, "容量"):
            play(Policies(schedule_restore_credit=schedule), "checkpoint-credit-wake")

    def test_refill_reuses_cached_tail_only_when_both_gaps_close(self):
        kept = ((12, 13), (15, 16))
        applied = ((11, 12), (15, 16))
        plan = Mock(side_effect=[(kept, applied, ((11, 11),), ((13, 13),)),
                                 (kept, applied, ((11, 11), (14, 14)), ((13, 14),))])
        tail = ((15, 16),)
        advance = Mock(side_effect=[(13, tail, tail), (16, (), ())])
        policy = Policies(plan_restore_refill=plan, advance_restore_watermark=advance)
        trace = play(policy, "checkpoint-refill-flow")
        self.assertIn("可查到 13", trace[0])
        self.assertIn("可查到 16", trace[1])
        self.assertEqual([call.args for call in plan.call_args_list],
                         [(10, ((12, 13), (15, 20)), applied, 6, b) for b in (3, 4)])
        self.assertEqual([call.args for call in advance.call_args_list], [
            (10, kept + ((11, 11),), applied + ((13, 13),)),
            (10, kept + ((11, 11), (14, 14)), applied + ((13, 14),))])

    def test_refill_rejects_partial_spend_on_double_gap(self):
        self.assertIn("预算", play(Policies(), "checkpoint-refill-demo")[-1])
        plan = Mock(return_value=(((12, 13), (15, 16)), ((11, 12), (15, 16)),
                                  ((11, 11), (14, 14)), ((13, 13),)))
        with self.assertRaisesRegex(ValueError, "预算"):
            play(Policies(plan_restore_refill=plan), "checkpoint-refill-budget")

    def test_watermark_carries_both_channels_into_receipt_lookup(self):
        advance = Mock(side_effect=[(11, ((13, 15),), ((12, 14),)),
                                    (14, ((15, 15),), ()), (15, (), ())])
        found = ("confirmed", {"tools": (6, 3)})
        resolve = Mock(side_effect=[("pending", None), found, found])
        policy = Policies(advance_restore_watermark=advance, resolve_restore_receipt=resolve)
        trace = play(policy, "checkpoint-watermark-flow")
        self.assertIn("pending", trace[0])
        self.assertIn("confirmed", trace[1])
        self.assertEqual([call.args for call in advance.call_args_list], [
            (11, ((13, 15),), ((12, 14),)),
            (11, ((13, 15), (12, 12)), ((12, 14),)),
            (14, ((15, 15),), ((15, 15),))])
        self.assertEqual([(call.args[1], call.args[3]) for call in resolve.call_args_list],
                         [(11, 13), (14, 13), (15, 13)])

    def test_watermark_rejects_skipping_unsealed_position(self):
        self.assertIn("封账", play(Policies(), "checkpoint-watermark-demo")[0])
        advance = Mock(return_value=(14, ((15, 15),), ()))
        with self.assertRaisesRegex(ValueError, "缺口"):
            play(Policies(advance_restore_watermark=advance), "checkpoint-watermark-gap")
        advance.assert_called_once()

    def test_receipt_query_uses_publication_history_after_lag(self):
        result = {"tools": (5, 3), "analysis": (2, 1), "report": (3, 1)}
        visible = {name: (*state, {}) for name, state in result.items()}
        publish = Mock(return_value=("published", visible))
        resolve = Mock(side_effect=[("expired", None), ("unpublished", None), ("pending", None),
                                    ("confirmed", result), ("expired", None)])
        policy = Policies(publish_replay_restore=publish, resolve_restore_receipt=resolve)
        self.assertIn("第 5 代", play(policy, "checkpoint-receipt-flow")[-1])
        publish.assert_called_once()
        calls = [call.args for call in resolve.call_args_list]
        self.assertEqual([(lo, hi, seq) for lo, hi, _, seq, _ in calls],
                         [(8, 11, 8), (8, 11, 10), (8, 11, 12), (8, 13, 12), (12, 13, 12)])
        self.assertEqual(set(calls[2][2]), {13})
        self.assertEqual(calls[3][2][12], ({"tools": 3, "analysis": 1, "report": 1}, result))
        self.assertEqual(calls[4][2], calls[3][2])

    def test_receipt_missing_above_closed_is_not_failure(self):
        self.assertIn("封账", play(Policies(), "checkpoint-receipt-demo")[0])
        resolve = Mock(side_effect=[("expired", None), ("unpublished", None), ("unpublished", None)])
        with self.assertRaisesRegex(ValueError, "连续封账"):
            play(Policies(resolve_restore_receipt=resolve), "checkpoint-receipt-lag")

    def test_publish_checks_candidates_and_receipt_race(self):
        base = {"tools": (4, 5, {}), "analysis": (1, 3, {}), "report": (2, 2, {})}
        raced = {**base, "report": (2, 2, {("R", 1, 0): (1, 1)})}
        final = {"tools": (5, 3, {}), "analysis": (2, 1, {}), "report": (3, 1, {})}
        prefixes = Mock(return_value={"tools": 3, "analysis": 1, "report": 1})
        ready = {name: ("restored", *state) for name, state in final.items()}
        fence = Mock(side_effect=list(ready.values()))
        publish = Mock(side_effect=[("broken", base), ("stale", raced), ("published", final)])
        policy = Policies(consistent_prefixes=prefixes, fence_replay_restore=fence,
                          publish_replay_restore=publish)
        self.assertIn("工具 3", play(policy, "checkpoint-publish-flow")[-1])
        prefixes.assert_called_once_with({"tools": 3, "analysis": 3, "report": 2}, checkpoint_edges())
        self.assertEqual([call.args for call in fence.call_args_list], [
            (4, 5, {}, 4, 3), (1, 3, {}, 1, 1), (2, 2, {}, 2, 1)])
        self.assertEqual(publish.call_args_list[1].args, (raced, base, ready, checkpoint_edges()))
        publish.assert_called_with(base, base, ready, checkpoint_edges())

    def test_publish_stops_on_partial_restore(self):
        self.assertIn("工具", play(Policies(), "checkpoint-publish-demo")[0])
        publish = Mock(return_value=("published", {}))
        with self.assertRaisesRegex(ValueError, "依赖"):
            play(Policies(publish_replay_restore=publish), "checkpoint-publish-race")
        publish.assert_called_once()

    def test_restore_fences_previous_generation_before_commit(self):
        b = ("B", 3, 0)
        kept = {("A", 2, 0): (1, 6)}
        full = {**kept, b: (5, 10)}
        fence = Mock(side_effect=[("restored", 5, 6, kept), ("fenced", 5, 6, kept),
                                  ("allow", 5, 6, kept)])
        commit = Mock(return_value=("committed", 10, full, (7, 10)))
        policy = Policies(fence_replay_restore=fence, commit_replay_delivery=commit)
        self.assertIn("7–10", play(policy, "checkpoint-fence-flow")[-1])
        self.assertEqual([call.args for call in fence.call_args_list], [
            (4, 10, full, 4, 6), (5, 6, kept, 4, None), (5, 6, kept, 5, None)])
        commit.assert_called_once_with(6, kept, (b, (5, 10), (7, 10)))

    def test_restore_rejects_cursor_only_guard(self):
        self.assertIn("游标", play(Policies(), "checkpoint-fence-demo")[-1])
        kept = {("A", 2, 0): (1, 6)}
        fence = Mock(side_effect=[("restored", 5, 6, kept), ("allow", 5, 6, kept)])
        with self.assertRaisesRegex(ValueError, "旧代"):
            play(Policies(fence_replay_restore=fence), "checkpoint-fence-aba")

    def test_commit_replans_then_preserves_concurrent_receipt(self):
        a, b, c = ("A", 8, 0), ("B", 9, 0), ("C", 10, 0)
        saved = {a: (7, 8)}
        merged = {**saved, c: (2, 3)}
        span = (7, 10)
        consume = Mock(side_effect=[("applied", 10, {b: span}, span),
                                    ("applied", 10, {**saved, b: span}, (9, 10))])
        commit = Mock(side_effect=[("retry", 8, saved, None),
                                   ("committed", 8, merged, None),
                                   ("committed", 10, {**merged, b: span}, (9, 10))])
        policy = Policies(apply_replay_delivery=consume, commit_replay_delivery=commit)
        self.assertIn("三条回执", play(policy, "checkpoint-commit-flow")[-1])
        self.assertEqual([call.args for call in consume.call_args_list],
                         [(6, {}, b, span), (8, saved, b, span)])
        self.assertEqual([call.args for call in commit.call_args_list], [
            (8, saved, (b, span, span)), (8, saved, (c, (2, 3), None)),
            (8, merged, (b, span, (9, 10)))])

    def test_commit_stops_before_applying_stale_plan(self):
        self.assertIn("游标", play(Policies(), "checkpoint-commit-demo")[0])
        commit = Mock(return_value=("committed", 10, {}, (7, 10)))
        with self.assertRaisesRegex(ValueError, "旧计划"):
            play(Policies(commit_replay_delivery=commit), "checkpoint-commit-race")
        commit.assert_called_once()

    def test_delivery_retries_after_commit_and_trims_overlap(self):
        a, b = ("A", 8, 0), ("B", 9, 0)
        saved = {a: (7, 8)}
        recover = Mock(side_effect=[(a,), (b,)])
        consume = Mock(side_effect=[("applied", 8, saved, (7, 8)),
                                    ("duplicate", 8, saved, None),
                                    ("applied", 10, {**saved, b: (8, 10)}, (9, 10))])
        policy = Policies(recover_replay_outbox=recover, apply_replay_delivery=consume)
        self.assertIn("9–10", play(policy, "checkpoint-delivery-flow")[-1])
        self.assertEqual(recover.call_args.args[1], (a,))
        self.assertEqual([call.args for call in consume.call_args_list], [
            (6, {}, a, (7, 8)), (8, saved, a, (7, 8)), (8, saved, b, (8, 10))])

    def test_delivery_rejects_reapplying_overlap(self):
        self.assertIn("重复", play(Policies(), "checkpoint-delivery-demo")[-1])
        saved = {("A", 8, 0): (7, 8)}
        consume = Mock(side_effect=[("applied", 8, saved, (7, 8)),
                                    ("duplicate", 8, saved, None),
                                    ("applied", 10, {**saved, ("B", 9, 0): (8, 10)}, (8, 10))])
        with self.assertRaisesRegex(ValueError, "后缀"):
            play(Policies(apply_replay_delivery=consume), "checkpoint-delivery-retry")

    def test_outbox_flow_advances_only_after_confirmation(self):
        ledger = {"A": (8, (("analysis", 2, 3), ("tools", 7, 8))),
                  "B": (9, (("report", 1, 1), ("tools", 9, 10)))}
        reserve = Mock(return_value=("reserved", 10, ledger))
        batch = (("A", 8, 1), ("B", 9, 0))
        recover = Mock(side_effect=[batch, (("B", 9, 1),)])
        policy = Policies(reserve_replay_dispatch=reserve, recover_replay_outbox=recover)
        self.assertIn("队列确认", play(policy, "checkpoint-outbox-flow")[-1])
        reserve.assert_called_once_with(9, ledger["B"][1], {"A": ledger["A"]}, ("B", *ledger["B"]))
        first, second = [call.args for call in recover.call_args_list]
        ack = ("A", 8, 0)
        self.assertEqual(first, (ledger, (ack, ack), 3))
        self.assertEqual(second, (ledger, (ack, *batch), 3))

    def test_outbox_rejects_overtaking_on_same_stream(self):
        self.assertIn("重启", play(Policies(), "checkpoint-outbox-demo")[-1])
        recover = Mock(return_value=(("A", 8, 1), ("B", 9, 0), ("B", 9, 1)))
        with self.assertRaisesRegex(ValueError, "按流"):
            play(Policies(recover_replay_outbox=recover), "checkpoint-outbox-restart")

    def test_reserve_flow_competes_against_committed_state(self):
        work = (("tools", 7, 8),)
        ledger = {"A": (8, work)}
        assemble = Mock(return_value=("ready", ("wait", work, 16)))
        decide = Mock(return_value=("dispatch", work))
        reserve = Mock(side_effect=[(s, 9, ledger) for s in ("reserved", "stale", "duplicate", "conflict")])
        policy = Policies(assemble_replay_snapshot=assemble, decide_replay_action=decide,
                          reserve_replay_dispatch=reserve)
        self.assertIn("版本 9", play(policy, "checkpoint-reserve-flow")[0])
        decide.assert_called_once_with(16, "wait", work, 16)
        first, rival, retry, changed = [c.args for c in reserve.call_args_list]
        self.assertEqual(first, (8, work, {}, ("A", 8, work)))
        self.assertEqual(rival, (9, (), ledger, ("B", 8, work)))
        self.assertEqual(retry, (9, (), ledger, first[-1]))
        self.assertNotEqual(changed[-1][-1], work)

    def test_reserve_rejects_duplicate_misclassified_as_stale(self):
        self.assertIn("响应丢失", play(Policies(), "checkpoint-reserve-demo")[0])
        ledger = {"A": (8, (("tools", 7, 8),))}
        reserve = Mock(side_effect=[(s, 9, ledger) for s in ("reserved", "stale", "stale")])
        with self.assertRaisesRegex(ValueError, "请求身份"):
            play(Policies(reserve_replay_dispatch=reserve), "checkpoint-reserve-race")

    def test_snapshot_rejects_fallback_to_complete_old_revision(self):
        self.assertIn("版本 7", play(Policies(), "checkpoint-snapshot-demo")[-1])
        assemble = Mock(return_value=("ready", ("wait", (("tools", 7, 8),), 16)))
        with self.assertRaisesRegex(ValueError, "缺少"):
            play(Policies(assemble_replay_snapshot=assemble), "checkpoint-snapshot-mix")

    def test_snapshot_only_forwards_complete_uncontested_batch(self):
        work = (("tools", 7, 8),)
        assemble = Mock(side_effect=[("incomplete", None), ("ready", ("wait", work, 16)),
                                     ("conflict", None)])
        decide = Mock(return_value=("dispatch", work))
        policy = Policies(assemble_replay_snapshot=assemble, decide_replay_action=decide)
        self.assertIn("冲突", play(policy, "checkpoint-snapshot-flow")[0])
        decide.assert_called_once_with(16, "wait", work, 16)
        first, complete, conflict = [call.args for call in assemble.call_args_list]
        self.assertNotIn((8, "wake", 16), first[1])
        self.assertEqual(complete, (8, (*first[1], (8, "wake", 16))))
        self.assertEqual(conflict, (8, (*complete[1], (8, "wake", 20))))

    def test_action_flow_rechecks_receipts_after_callback(self):
        rest = (("tools", 7, 8),)
        wake = Mock(side_effect=[16, None, 16])
        timer = Mock(return_value=(5, None, (1,)))
        seal = Mock(side_effect=[("sealed", {"tools": 8}), ("wait", {"tools": 5})])
        pending = Mock(side_effect=[(), rest])
        decide = Mock(side_effect=[("commit", ()), ("dispatch", rest), ("refresh", ())])
        policy = Policies(next_replay_wakeup=wake, filter_replay_timers=timer,
                          seal_replay_round=seal, pending_replay_spans=pending,
                          decide_replay_action=decide)
        self.assertIn("刷新", play(policy, "checkpoint-action-flow")[-1])
        self.assertEqual(wake.call_args_list[1:], pending.call_args_list)
        self.assertEqual([c.args[2] for c in pending.call_args_list],
                         [(("tools", 2, 6, 8),), (("tools", 2, 6, 6),)])
        self.assertEqual([c.args for c in decide.call_args_list[:2]],
                         [(16, "sealed", (), None), (16, "wait", rest, 16)])

    def test_action_rejects_dispatch_after_completion(self):
        self.assertIn("回执", play(Policies(), "checkpoint-action-demo")[0])
        decide = Mock(return_value=("dispatch", (("tools", 6, 8),)))
        with self.assertRaisesRegex(ValueError, "最新快照"):
            play(Policies(decide_replay_action=decide), "checkpoint-action-race")

    def test_timer_flow_persists_consumed_generation(self):
        wake = Mock(side_effect=[16, 20])
        consume = Mock(side_effect=[(9, None, (3,)), (9, None, ())])
        policy = Policies(next_replay_wakeup=wake, filter_replay_timers=consume)
        self.assertIn("触发一次", play(policy, "checkpoint-timer-flow")[0])
        first, second = [call.args for call in consume.call_args_list]
        self.assertEqual(first[:2], (7, 16))
        self.assertEqual(first[2][:2], (("set", 8, 20), ("set", 9, 16)))
        self.assertEqual(first[2][3], first[2][4])
        self.assertEqual(second[:2], (9, None))
        self.assertEqual(second[2][0], ("set", 9, 16))

    def test_timer_rejects_old_generation_at_same_deadline(self):
        self.assertIn("第 7 代", play(Policies(), "checkpoint-timer-demo")[0])
        policy = Policies(filter_replay_timers=Mock(return_value=(9, None, (2,))))
        with self.assertRaisesRegex(ValueError, "代号"):
            play(policy, "checkpoint-timer-race")

    def test_wake_flow_checks_expiry_then_reschedules(self):
        wake = Mock(side_effect=[16, 20])
        pending = Mock(side_effect=[(), (("tools", 6, 8),)])
        policy = Policies(next_replay_wakeup=wake, pending_replay_spans=pending)
        self.assertIn("改到 20", play(policy, "checkpoint-wake-flow")[0])
        initial, updated = [call.args for call in wake.call_args_list]
        self.assertEqual([call.args for call in pending.call_args_list],
                         [(*initial[:-1], 15), (*initial[:-1], 16)])
        self.assertEqual(updated[2], (*initial[2], ("tools", 2, 6, 8)))
        self.assertEqual(updated[-1], 11)

    def test_wake_rejects_first_expiry_without_work(self):
        self.assertIn("最早", play(Policies(), "checkpoint-wake-demo")[-1])
        policy = Policies(next_replay_wakeup=Mock(return_value=12))
        with self.assertRaisesRegex(ValueError, "仍有其他租约"):
            play(policy, "checkpoint-wake-overlap")

    def test_lease_flow_waits_for_receipt_after_expiry(self):
        pending = Mock(side_effect=[(), (("tools", 6, 8),)])
        seal = Mock(side_effect=[("wait", {"tools": 3}), ("sealed", {"tools": 10})])
        policy = Policies(pending_replay_spans=pending, seal_replay_round=seal)
        self.assertIn("仍等待", play(policy, "checkpoint-lease-flow")[0])
        before, expired = [call.args for call in pending.call_args_list]
        self.assertEqual(before[:-1], expired[:-1])
        self.assertEqual((before[-1], expired[-1]), (19, 20))
        first, second = [call.args for call in seal.call_args_list]
        self.assertEqual(first[1:], before[:3])
        self.assertEqual(second[-1], (*first[-1], ("tools", 2, 6, 8)))

    def test_lease_scene_rejects_stale_completion(self):
        self.assertIn("到期", play(Policies(), "checkpoint-lease-demo")[-1])
        policy = Policies(pending_replay_spans=Mock(return_value=()))
        with self.assertRaisesRegex(ValueError, "旧尝试"):
            play(policy, "checkpoint-lease-expiry")

    def test_seal_rejects_partial_visibility(self):
        self.assertIn("尝试 2", play(Policies(), "checkpoint-seal-demo")[0])
        seal = Mock(return_value=("wait", {"tools": 3, "analysis": 1, "report": 1}))
        with self.assertRaisesRegex(ValueError, "轮初位置"):
            play(Policies(seal_replay_round=seal), "checkpoint-seal-retry")

    def test_seal_flow_replaces_only_stale_attempt(self):
        first = (("report", 1, 1), ("tools", 4, 4))
        schedule = Mock(return_value=(first, (("analysis", 2, 3),), (("report", 2, 2),)))
        seal = Mock(side_effect=[("wait", {"tools": 3, "analysis": 1, "report": 0}),
                                 ("sealed", {"tools": 4, "analysis": 1, "report": 1})])
        policy = Policies(schedule_prefix_replay=schedule, seal_replay_round=seal)
        self.assertIn("同时可见", play(policy, "checkpoint-seal-flow")[0])
        early, complete = [call.args for call in seal.call_args_list]
        self.assertEqual(early[:3], (schedule.call_args.args[0], first, {"report": 1, "tools": 2}))
        self.assertEqual(early[-1][-1], ("tools", 1, 4, 4))
        self.assertEqual(complete, (*early[:3], (*early[-1], ("tools", 2, 4, 4))))

    def test_replay_rejects_same_round_visibility(self):
        self.assertIn("轮末", play(Policies(), "checkpoint-replay-demo")[-1])
        early = ((("analysis", 2, 3), ("report", 1, 1), ("tools", 4, 4)),
                 (("report", 2, 2),))
        policy = Policies(schedule_prefix_replay=Mock(return_value=early))
        with self.assertRaisesRegex(ValueError, "轮初"):
            play(policy, "checkpoint-replay-rounds")

    def test_replay_flow_excludes_unsupported_tail(self):
        ready = {"tools": 4, "analysis": 3, "report": 2}
        recover = Mock(return_value=ready)
        schedule = Mock(return_value=((("report", 1, 1), ("tools", 4, 4)),
                                      (("analysis", 2, 3),), (("report", 2, 2),)))
        policy = Policies(consistent_prefixes=recover, schedule_prefix_replay=schedule)
        self.assertIn("不重新调用", play(policy, "checkpoint-replay-flow")[-1])
        durable, edges = recover.call_args.args
        self.assertEqual(durable, {**ready, "report": 3})
        schedule.assert_called_once_with({"tools": 3, "analysis": 1, "report": 0}, ready, edges)

    def test_batch_rejects_double_charging_shared_records(self):
        self.assertIn("预算", play(Policies(), "checkpoint-batch-demo")[0])
        select = Mock(return_value=("preview", "report"))
        with self.assertRaisesRegex(ValueError, "只占一次"):
            play(Policies(select_recovery_targets=select), "checkpoint-batch-budget")

    def test_batch_flow_keeps_missing_and_free_targets_distinct(self):
        plan = Mock(side_effect=[(("analysis", 2, 3), ("tools", 4, 4)),
                                 (("analysis", 2, 2), ("tools", 4, 4)), None, ()])
        select = Mock(side_effect=[("analysis", "preview", "report"), ("analysis", "preview")])
        policy = Policies(plan_prefix_fetch=plan, select_recovery_targets=select)
        self.assertIn("缺档", play(policy, "checkpoint-batch-flow")[-1])
        self.assertEqual([c.args[2] for c in plan.call_args_list],
                         [{"report": 2}, {"analysis": 2}, {"report": 3}, {"report": 1}])
        first, second = select.call_args_list
        self.assertIsNone(first.args[0]["latest"])
        self.assertEqual(first.args[0]["preview"], ())
        self.assertEqual(first.args[:2], second.args[:2])
        self.assertEqual((first.args[2], second.args[2]), (3, 2))

    def test_gap_flow_explains_failed_plan_then_changes_one_bound(self):
        plan = Mock(return_value=None)
        explain = Mock(side_effect=[(0, 1), (3,), None])
        policy = Policies(plan_prefix_fetch=plan, explain_prefix_gap=explain)
        self.assertIn("工具第 4 条", play(policy, "checkpoint-gap-flow")[0])
        original, expanded, restored = [call.args for call in explain.call_args_list]
        self.assertEqual(original, plan.call_args.args[1:])
        self.assertEqual(expanded, (original[0], {"report": 3}, original[2]))
        self.assertEqual(restored, ({**original[0], "tools": 4}, *original[1:]))

    def test_gap_rejects_shortcut_outside_target(self):
        self.assertIn("前两条", play(Policies(), "checkpoint-gap-demo")[-1])
        policy = Policies(explain_prefix_gap=Mock(return_value=(3,)))
        with self.assertRaisesRegex(ValueError, "只要求报告前两条"):
            play(policy, "checkpoint-gap-chain")

    def test_fetch_limit_rejects_partial_plan(self):
        self.assertIn("归档", play(Policies(), "checkpoint-fetch-demo")[-1])
        plan = Mock(return_value=())
        with self.assertRaisesRegex(ValueError, "超出归档"):
            play(Policies(plan_prefix_fetch=plan), "checkpoint-fetch-limit")
        plan.assert_called_once()

    def test_fetch_flow_keeps_unreadable_local_suffix(self):
        plan = Mock(side_effect=[None, (("analysis", 2, 3), ("tools", 4, 4))])
        recover = Mock(return_value={"tools": 4, "analysis": 3, "report": 2})
        policy = Policies(plan_prefix_fetch=plan, consistent_prefixes=recover)
        self.assertIn("仍缺少", play(policy, "checkpoint-fetch-flow")[-1])
        first, second = plan.call_args_list
        self.assertEqual(first.args[2], {"report": 3})
        self.assertEqual(second.args[2], {"report": 2})
        self.assertEqual(first.args[:2], second.args[:2])
        recover.assert_called_once_with({"tools": 4, "analysis": 3, "report": 3}, second.args[3])

    def test_demo_without_solution(self):
        self.assertIn("落盘", play(Policies(), "checkpoint-demo")[0])
        with self.assertRaisesRegex(ValueError, "LAB-421"):
            play(Policies(), "checkpoint-cascade")

    def test_reject_single_pass_recovery(self):
        recover = Mock(return_value={"tools": 3, "analysis": 1, "report": 3})
        with self.assertRaisesRegex(ValueError, "重新检查报告"):
            play(Policies(consistent_prefixes=recover), "checkpoint-cascade")

    def test_catchup_changes_only_tool_durability(self):
        recover = Mock(side_effect=[{"tools": 3, "analysis": 1, "report": 1},
                                    {"tools": 4, "analysis": 4, "report": 3}])
        lines = play(Policies(consistent_prefixes=recover), "checkpoint-catchup")
        self.assertIn("完整恢复", lines[-1])
        first, second = recover.call_args_list
        self.assertEqual(first.args, ({"tools": 3, "analysis": 4, "report": 3}, checkpoint_edges()))
        self.assertEqual(second.args, ({"tools": 4, "analysis": 4, "report": 3}, checkpoint_edges()))
