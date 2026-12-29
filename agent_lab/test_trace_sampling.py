import unittest
from fractions import Fraction
from unittest.mock import Mock

from .runtime import Policies
from .trace_sampling import order_samples, play


class SamplingTests(unittest.TestCase):
    def test_report_rechecks_access_after_repair(self):
        refs = ("a", "b", "keep")
        path = ("a", "busy", "b")
        report = Mock(side_effect=[("current", refs), ("historical", ()),
                                   ("redacted", ()), ("redacted", ())])
        policy = Policies(repair_witness_path=Mock(return_value=path),
                          apply_witness_repair=Mock(return_value=("applied", 8, refs)),
                          reconcile_repair_timeout=Mock(return_value="applied"),
                          verify_witness_certificate=Mock(return_value=True),
                          summarize_witness_repair=report)
        self.assertIn("未发送", play(policy, "sampling-report-flow")[-1])
        policy.reconcile_repair_timeout.assert_called_once_with(
            ("op7", 7, path), 8, 8, 8, ((8, "op7", path),))
        self.assertEqual(policy.verify_witness_certificate.call_args.args[2], refs)
        self.assertEqual([(c.args[2], "b" in c.args[-1]) for c in report.call_args_list],
                         [(8, True), (9, True), (8, False), (9, False)])
        policy.reconcile_repair_timeout.return_value = "gap"
        with self.assertRaisesRegex(ValueError, "尚未确认"):
            play(policy, "sampling-report-flow")
        self.assertEqual(report.call_count, 4)

    def test_report_rejects_partial_disclosure(self):
        self.assertIn("版本 9", play(Policies(), "sampling-report-demo")[0])
        report = Mock(side_effect=[("current", ("a", "b", "keep")), ("historical", ()),
                                   ("redacted", ("a", "keep"))])
        with self.assertRaisesRegex(ValueError, "部分引用"):
            play(Policies(summarize_witness_repair=report), "sampling-report-redact")

    def test_timeout_replays_one_write_against_different_logs(self):
        apply = Mock(return_value=("applied", 8, ("a", "b")))
        recover = Mock(side_effect=["wait", "applied", "unknown", "superseded"])
        policy = Policies(apply_witness_repair=apply, reconcile_repair_timeout=recover)
        self.assertIn("曾成功", play(policy, "sampling-timeout-flow")[0])
        apply.assert_called_once()
        lag, synced, expired, other = [call.args for call in recover.call_args_list]
        self.assertEqual(lag[0], ("op7", 7, apply.call_args.args[-1]))
        self.assertEqual(synced[1:4], (9, 8, 9))
        self.assertEqual(expired[-1], synced[-1][:1])
        self.assertEqual(synced[-1][1][2], other[-1][0][2])
        self.assertNotEqual(synced[-1][1][1], other[-1][0][1])

    def test_timeout_rejects_retry_during_lag(self):
        self.assertIn("超时", play(Policies(), "sampling-timeout-demo")[0])
        policy = Policies(reconcile_repair_timeout=Mock(return_value="retry"))
        with self.assertRaisesRegex(ValueError, "日志窗口"):
            play(policy, "sampling-timeout-lag")

    def test_commit_replays_version_and_permission_changes_separately(self):
        path = ("a", "busy", "b")
        chosen = ("busy", "keep")
        plan = Mock(return_value=path)
        apply = Mock(side_effect=[("stale", 9, chosen), ("invalid", 7, chosen),
                                  ("applied", 8, ("a", "b", "keep"))])
        policy = Policies(repair_witness_path=plan, apply_witness_repair=apply)
        self.assertIn("版本 8", play(policy, "sampling-commit-flow")[0])
        stale, revoked, valid = [call.args for call in apply.call_args_list]
        plan.assert_called_once_with(*valid[2:5])
        self.assertEqual(stale, (7, 9, *valid[2:]))
        self.assertEqual(revoked, (7, 7, valid[2][:-1], *valid[3:]))
        self.assertEqual(valid[2][-1], "b")
        self.assertEqual(valid[-1], path)

    def test_commit_rejects_partial_update(self):
        self.assertIn("版本", play(Policies(), "sampling-commit-demo")[0])
        apply = Mock(side_effect=[("stale", 9, ("busy", "keep")), ("invalid", 7, ("keep",))])
        with self.assertRaisesRegex(ValueError, "不得先删除"):
            play(Policies(apply_witness_repair=apply), "sampling-commit-race")

    def test_repair_rechecks_live_set_after_whole_path(self):
        repair = Mock(side_effect=[None, ("a", "busy", "b")])
        verify = Mock(return_value=True)
        policy = Policies(repair_witness_path=repair, verify_witness_certificate=verify)
        self.assertIn("恢复三份", play(policy, "sampling-repair-flow")[0])
        first, second = repair.call_args_list
        self.assertEqual(first.args[0] + ("b",), second.args[0])
        live, domains, restored, cover = verify.call_args.args
        self.assertEqual((live, domains), second.args[:2])
        self.assertIn("old", domains)
        self.assertNotIn("old", live)
        self.assertEqual(restored, ("a", "b", "keep"))
        self.assertEqual(len(cover), 3)

    def test_repair_rejects_revoked_shortcut(self):
        self.assertIn("撤销", play(Policies(), "sampling-repair-demo")[0])
        policy = Policies(repair_witness_path=Mock(return_value=("old",)))
        with self.assertRaisesRegex(ValueError, "撤销"):
            play(policy, "sampling-repair-chain")

    def test_proof_checks_unselected_replica(self):
        self.assertIn("第三条", play(Policies(), "sampling-proof-demo")[1])
        verify = Mock(side_effect=[False, True])
        play(Policies(verify_witness_certificate=verify), "sampling-proof-gap")
        partial, complete = verify.call_args_list
        self.assertEqual(partial.args[:3], complete.args[:3])
        ids, domains, chosen, cover = partial.args
        self.assertIn("r3", ids)
        self.assertNotIn("r3", chosen)
        self.assertEqual(domains["r3"], ("east", "Z"))
        self.assertNotIn(("collector", "Z"), cover)
        self.assertIn(("region", "east"), complete.args[-1])

    def test_proof_flow_requires_independent_agreement(self):
        count = Mock(side_effect=[3, 2])
        verify = Mock(side_effect=[True, False, True, False, True])
        policy = Policies(independent_witness_count=count, verify_witness_certificate=verify)
        with self.assertRaisesRegex(ValueError, "漏掉"):
            play(policy, "sampling-proof-flow")
        count.assert_not_called()
        with self.assertRaisesRegex(ValueError, "不一致"):
            play(policy, "sampling-proof-flow")
        self.assertIn("三条无法", play(policy, "sampling-proof-flow")[-1])
        count.assert_called_with(*verify.call_args.args[:2])

    def test_domain_flow_uses_all_snapshot_witnesses(self):
        witness = Mock(return_value=("r1", "r2", "r3"))
        count = Mock(side_effect=[1, 2])
        policy = Policies(witness_sampling_snapshot=witness, independent_witness_count=count)
        self.assertIn("r2 与 r3", play(policy, "sampling-domain-flow")[0])
        target, revision, reports, required = witness.call_args.args
        self.assertEqual((revision, required), (7, 3))
        self.assertEqual(set(reports), {(7, r, k, p, p) for r in witness.return_value
                                       for k, p in target.items()})
        first, full = count.call_args_list
        self.assertEqual(first.args[0], ("r1", "r2"))
        self.assertEqual(full.args[0], witness.return_value)
        self.assertEqual(first.args[1], full.args[1])

    def test_domain_scene_rejects_greedy_choice(self):
        self.assertIn("采集器", play(Policies(), "sampling-domain-demo")[0])
        policy = Policies(independent_witness_count=Mock(return_value=1))
        with self.assertRaisesRegex(ValueError, "重新安排"):
            play(policy, "sampling-domain-rematch")

    def test_snapshot_rejects_union_of_supporters(self):
        self.assertIn("版本 6", play(Policies(), "sampling-snapshot-demo")[-1])
        witness = Mock(return_value=("r1", "r2"))
        with self.assertRaisesRegex(ValueError, "只有 r2"):
            play(Policies(witness_sampling_snapshot=witness), "sampling-snapshot-split")
        witness.assert_called_once()

    def test_snapshot_flow_filters_versions_before_individual_checks(self):
        sixth, one = Fraction(1, 6), Fraction(1)
        support = Mock(side_effect=[((sixth, sixth),), ((one, one),)])
        witness = Mock(side_effect=[None, ("r1", "r2")])
        policy = Policies(supported_sampling_ranges=support, witness_sampling_snapshot=witness)
        self.assertIn("同时引用", play(policy, "sampling-snapshot-flow")[0])
        self.assertEqual([[r[0] for r in call.args[1]] for call in support.call_args_list],
                         [["r1", "r2"], ["r2", "r3"]])
        before, after = witness.call_args_list
        self.assertEqual(before.args[2][-1], (6, "r1", "C", one, one))
        self.assertEqual(after.args[2], (*before.args[2], (7, "r1", "C", one, one)))

    def test_support_gap_survives_duplicate_delivery(self):
        self.assertIn("重发", play(Policies(), "sampling-support-demo")[1])
        solve = Mock(return_value=((Fraction(1, 6), Fraction(1)),))
        with self.assertRaisesRegex(ValueError, "空档"):
            play(Policies(supported_sampling_ranges=solve), "sampling-support-gap")
        allowed, reports, required = solve.call_args.args
        self.assertEqual((allowed, required), ((Fraction(1, 6), Fraction(1)), 2))
        self.assertEqual(reports[0], reports[-1])

    def test_support_flow_replays_each_component(self):
        a, b = Fraction(1, 6), Fraction(1)
        solve = Mock(return_value=((a, a), (b, b)))
        classify = Mock(side_effect=["mixed", "always"])
        policy = Policies(supported_sampling_ranges=solve, classify_shared_sampling=classify)
        self.assertIn("不能断言", play(policy, "sampling-support-flow")[-1])
        first, second = classify.call_args_list
        self.assertEqual(first.args[0][:-1], second.args[0][:-1])
        for call, value in ((first, a), (second, b)):
            rows, threshold = call.args
            self.assertEqual(threshold, Fraction(1, 2))
            row = dict(rows)["C"]
            self.assertEqual((row.low, row.high), (value, value))

    def test_sampling_budget_rejects_greedy_plan_before_reading(self):
        self.assertIn("预算", play(Policies(), "sampling-budget-demo")[0])
        classify = Mock()
        plan = Mock(side_effect=[("A",), ("B", "C")])
        policy = Policies(plan_sampling_reads=plan, classify_shared_sampling=classify)
        with self.assertRaisesRegex(ValueError, "组合收益"):
            play(policy, "sampling-budget-flow")
        classify.assert_not_called()
        self.assertIn("共花 4", play(policy, "sampling-budget-plan")[0])
        classify.assert_not_called()

    def test_sampling_budget_only_pins_selected_instances(self):
        plan = Mock(return_value=("B", "C"))
        classify = Mock(side_effect=["mixed", "always"])
        policy = Policies(plan_sampling_reads=plan, classify_shared_sampling=classify)
        self.assertIn("触发告警", play(policy, "sampling-budget-flow")[-1])
        before, after = classify.call_args_list
        self.assertEqual(before.args, plan.call_args.args[:2])
        self.assertEqual(plan.call_args.args[2:], ({"A": 3, "B": 2, "C": 2}, 4))
        old, new = dict(before.args[0]), dict(after.args[0])
        self.assertEqual({key for key in old if old[key] != new[key]}, {"B", "C"})
        for key, p in (("B", Fraction(1, 6)), ("C", Fraction(1))):
            self.assertEqual((new[key].low, new[key].high), (p, p))

    def test_audit_distinguishes_irreducible_from_shortest(self):
        best = (("C", Fraction(1, 3)),)
        flip = Mock(return_value=best)
        audit = Mock(side_effect=["irreducible", "redundant", "irreducible"])
        policy = Policies(flip_sampling_alert=flip, audit_sampling_flip=audit)
        self.assertIn("一个实例", play(policy, "sampling-audit-flow")[0])
        pair, extended, shortest = audit.call_args_list
        self.assertEqual(extended.args[-1], pair.args[-1] + best)
        self.assertEqual(shortest.args, (*flip.call_args.args, best))
        self.assertEqual(pair.args[:-1], shortest.args[:-1])

    def test_audit_can_reject_redundancy_without_planner(self):
        self.assertIn("方案一", play(Policies(), "sampling-audit-demo")[-1])
        audit = Mock(return_value="irreducible")
        with self.assertRaisesRegex(ValueError, "撤销"):
            play(Policies(audit_sampling_flip=audit), "sampling-audit-drop")
        self.assertEqual(audit.call_count, 2)

    def test_flip_replays_first_plan_from_threshold(self):
        half, one = Fraction(1, 2), Fraction(1)
        flip = Mock(side_effect=[(("A", half), ("B", half)), (("A", one),)])
        policy = Policies(flip_sampling_alert=flip)
        self.assertIn("一半", play(Policies(), "sampling-flip-demo")[1])
        self.assertIn("未修改", play(policy, "sampling-flip-edge")[-1])
        first, second = flip.call_args_list
        self.assertEqual(first.args[:2], second.args[:2])
        self.assertEqual(first.args[2], {"A": one, "B": one, "C": Fraction(1, 4)})
        self.assertEqual(second.args[2], {"A": half, "B": half, "C": Fraction(1, 4)})

    def test_flip_requires_mixed_classification_before_replay(self):
        classify = Mock(side_effect=["always", "mixed"])
        flip = Mock(return_value=(("A", Fraction(1, 2)),))
        policy = Policies(classify_shared_sampling=classify, flip_sampling_alert=flip)
        with self.assertRaisesRegex(ValueError, "两种告警"):
            play(policy, "sampling-flip-flow")
        flip.assert_not_called()
        with self.assertRaisesRegex(ValueError, "实例数量"):
            play(policy, "sampling-flip-flow")
        self.assertEqual(classify.call_args.args, flip.call_args.args[:2])

    def test_shared_thresholds_without_prior_labs(self):
        self.assertIn("共用", play(Policies(), "sampling-shared-demo")[0])
        classify = Mock(side_effect=["always", "mixed", "never"])
        policy = Policies(classify_shared_sampling=classify)
        self.assertIn("必达", play(policy, "sampling-shared-alert")[0])
        self.assertEqual([c.args[1] for c in classify.call_args_list],
                         [Fraction(1, 3), Fraction(4, 9), Fraction(1, 2)])

    def test_shared_flow_changes_only_grouping_assumption(self):
        bound = Mock(return_value=(Fraction(1, 6), Fraction(2, 3)))
        classify = Mock(return_value="mixed")
        policy = Policies(bound_slow_share=bound, classify_shared_sampling=classify)
        with self.assertRaisesRegex(ValueError, "1/3"):
            play(policy, "sampling-shared-flow")
        grouped = classify.call_args.args[0]
        self.assertEqual([key for key, _ in grouped], ["A", "A", "B"])
        bound.assert_called_once_with(tuple(row for _, row in grouped))
        classify.side_effect = ["always", "mixed", "never"]
        self.assertIn("独立", play(policy, "sampling-shared-flow")[0])

    def test_range_alert_needs_only_bounds(self):
        self.assertIn("1/3", play(Policies(), "sampling-range-demo")[-1])
        bound = Mock(return_value=(Fraction(1, 5), Fraction(3, 7)))
        policy = Policies(bound_slow_share=bound)
        self.assertIn("跨过", play(policy, "sampling-range-alert")[0])
        bound.return_value = (Fraction(1, 5), Fraction(1, 2))
        with self.assertRaisesRegex(ValueError, "分母"):
            play(policy, "sampling-range-alert")

    def test_range_flow_replays_two_feasible_configurations(self):
        bound = Mock(return_value=(Fraction(1, 5), Fraction(3, 7)))
        estimate = Mock(side_effect=[Fraction(1, 5), Fraction(3, 7), Fraction(1, 5), Fraction(1, 5)])
        policy = Policies(bound_slow_share=bound, estimate_slow_share=estimate)
        play(policy, "sampling-range-flow")
        ranges = bound.call_args.args[0]
        self.assertEqual(estimate.call_count, 2)
        for call in estimate.call_args_list:
            for row, interval in zip(call.args[0], ranges, strict=True):
                self.assertEqual((row.trace_id, row.slow), (interval.trace_id, interval.slow))
                self.assertLessEqual(interval.low, row.inclusion)
                self.assertLessEqual(row.inclusion, interval.high)
        with self.assertRaisesRegex(ValueError, "复现"):
            play(policy, "sampling-range-flow")

    def test_size_comparison_is_independent(self):
        self.assertIn("权重", play(Policies(), "sampling-size-demo")[0])
        size = Mock(side_effect=[Fraction(50, 33), Fraction(25, 9)])
        lines = play(Policies(effective_sample_size=size), "sampling-size-compare")
        self.assertIn("甲批的权重更集中", lines[0])
        first, second = (call.args[0] for call in size.call_args_list)
        self.assertEqual(first, (*order_samples(), order_samples()[-1]))
        self.assertEqual([(row.slow, 1 / row.inclusion) for row in second],
                         [(True, 2), (False, 4), (False, 4)])

    def test_size_flow_compares_identical_inputs(self):
        estimate = Mock(return_value=Fraction(1, 5))
        size = Mock(side_effect=[Fraction(50, 33), Fraction(25, 9)])
        policy = Policies(estimate_slow_share=estimate, effective_sample_size=size)
        play(policy, "sampling-size-flow")
        self.assertEqual(estimate.call_args_list, size.call_args_list)
        estimate.return_value = Fraction(2, 3)
        with self.assertRaisesRegex(ValueError, "加权占比"):
            play(policy, "sampling-size-flow")
        self.assertEqual(size.call_count, 2)

    def test_size_rejects_distinct_count(self):
        policy = Policies(effective_sample_size=Mock(return_value=Fraction(3)))
        with self.assertRaisesRegex(ValueError, "平方和"):
            play(policy, "sampling-size-compare")

    def test_impact_single_needs_no_estimator(self):
        self.assertIn("投递", play(Policies(), "sampling-impact-demo")[0])
        impact = Mock(return_value=("f1", Fraction(1), Fraction(4, 5)))
        lines = play(Policies(most_influential_call=impact), "sampling-impact-single")
        self.assertIn("4/5", lines[0])

    def test_impact_flow_excludes_every_copy_and_checks_both_estimates(self):
        rows = order_samples()
        impact = Mock(return_value=("f1", Fraction(1), Fraction(4, 5)))
        estimate = Mock(side_effect=[Fraction(1, 5), Fraction(1), Fraction(1, 5), Fraction(0)])
        policy = Policies(most_influential_call=impact, estimate_slow_share=estimate)
        self.assertIn("保留原始证据", play(policy, "sampling-impact-flow")[-1])
        impact.assert_called_once_with((*rows, rows[-1]))
        self.assertEqual([c.args[0] for c in estimate.call_args_list], [(*rows, rows[-1]), rows[:2]])
        with self.assertRaisesRegex(ValueError, "复算"):
            play(policy, "sampling-impact-flow")

    def test_demo_without_student_policy(self):
        self.assertIn("1/8", play(Policies(), "sampling-demo")[0])
        with self.assertRaisesRegex(ValueError, "LAB-405"):
            play(Policies(), "sampling-tail")

    def test_replay_delivers_duplicates_to_student(self):
        solve = Mock(return_value=Fraction(1, 5))
        policy = Policies(estimate_slow_share=solve)
        rows = order_samples()
        self.assertIn("1/5", play(policy, "sampling-tail")[-1])
        solve.assert_called_once_with(rows)
        self.assertIn("5 条", play(policy, "sampling-replay")[0])
        solve.assert_called_with((*rows, rows[0], rows[0]))

    def test_raw_sample_share_is_not_an_estimate(self):
        policy = Policies(estimate_slow_share=Mock(return_value=Fraction(2, 3)))
        with self.assertRaisesRegex(ValueError, "加权分母"):
            play(policy, "sampling-tail")
