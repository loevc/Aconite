from unittest import TestCase
from unittest.mock import Mock

from .dialogue import CALLS
from .multiplex import COSTS, FOREIGN, PARTS, REQUESTS, STREAMS, Answer, Proposal, Settlement, packets, play
from .runtime import Policies


class MultiplexTests(TestCase):
    def test_source_labels_keep_archive_duplicates_for_audit(self):
        source = packets(REQUESTS, "ok")
        a, b = source[0], source[4]
        policy = Policies(settle_repair=Mock(return_value=Settlement(2, 1, (), (a, b))),
                          packet_origins=Mock(return_value=((0, 1, "both"), (1, 2, "archive"))))
        self.assertEqual(play(policy, "origin-replay"), ("[0,1) both", "[1,2) archive"))
        policy.settle_repair.assert_called_once_with(a.key, (0, 1), (a,), (b, a, a))
        policy.packet_origins.assert_called_once_with((a, b), (a,), (b, a, a))

    def test_origin_standalone_and_incomplete_replay(self):
        hook = Mock(return_value=((0, 2, "live"),))
        policy = Policies(packet_origins=hook, settle_repair=Mock(return_value=Settlement(1, 0, (1,), ())))
        self.assertEqual(play(policy, "origin-repeat"), ("[0,2) live",))
        self.assertEqual(hook.call_args.args[2], ())
        with self.assertRaises(ValueError):
            play(policy, "origin-replay")
        self.assertEqual(hook.call_count, 1)

    def test_stops_preserve_different_outstanding_packets(self):
        for case, cap, missing, cost in (("retry-stall", 3, (0, 1), 0), ("retry-limit", 1, (1,), 1)):
            def once(wanted, limit, fetch, reconcile):
                self.assertEqual(limit, cap)
                late, fetched = fetch(wanted)
                self.assertEqual((late, len(fetched)), ((), cost))
                return reconcile(late, fetched)

            policy = Policies(retry_missing=once, settle_repair=Mock(return_value=Settlement(cost, 0, missing, ())))
            self.assertEqual(play(policy, case), (f"rounds=1 billed={cost} missing={missing}", "stopped"))

    def test_partial_archive_is_retained_across_rounds(self):
        source = packets(REQUESTS, "ok")
        a, b = source[0], source[4]

        def two_rounds(wanted, limit, fetch, reconcile):
            self.assertEqual((wanted, limit), ((0, 1), 2))
            self.assertEqual(reconcile(*fetch(wanted)).missing, (1,))
            return reconcile(*fetch((1,)))

        for case, late, fetched in (("retry-tail", (), (a, b)), ("retry-arrival", (b,), (a,))):
            hook = Mock(side_effect=[Settlement(1, 0, (1,), ()), Settlement(len(fetched), 0, (), (a, b))])
            policy = Policies(settle_repair=hook, retry_missing=two_rounds)
            self.assertEqual(play(policy, case), (f"rounds=2 billed={len(fetched)} missing=()", "logs=no space"))
            hook.assert_called_with("logs-1", (0, 1), late, fetched)

    def test_retry_cannot_reissue_whole_request(self):
        def repeat(wanted, limit, fetch, reconcile):
            reconcile(*fetch(wanted))
            fetch(wanted)

        policy = Policies(settle_repair=Mock(return_value=Settlement(1, 0, (1,), ())), retry_missing=repeat)
        with self.assertRaisesRegex(ValueError, "缺失位置"):
            play(policy, "retry-tail")

    def test_overlap_uses_original_log_packets(self):
        source = packets(REQUESTS, "ok")
        a, b = source[0], source[4]
        hook = Mock(side_effect=[Settlement(2, 1, (), (a, b)), Settlement(0, 0, (), (a, b))])
        policy = Policies(settle_repair=hook)
        self.assertEqual(play(policy, "settle-overlap"), ("billed=2 redundant=1 missing=()", "logs=no space"))
        hook.assert_called_once_with("logs-1", (0, 1), (a,), (b, a, a))
        self.assertEqual(play(policy, "settle-late")[0], "billed=0 redundant=0 missing=()")
        hook.assert_called_with("logs-1", (0, 1), (b, a), ())

    def test_gap_and_conflict_do_not_display_partial_evidence(self):
        hook = Mock(return_value=Settlement(1, 0, (1,), ()))
        policy = Policies(settle_repair=hook)
        self.assertEqual(play(policy, "settle-missing")[-1], "stopped")
        hook.return_value = Settlement(1, 0, (1,), hook.call_args.args[3])
        with self.assertRaises(ValueError):
            play(policy, "settle-missing")
        hook.side_effect = ValueError("conflict")
        with self.assertRaisesRegex(ValueError, "conflict"):
            play(policy, "settle-conflict")
        late, fetched = hook.call_args.args[2:]
        self.assertEqual(late[0].seq, fetched[-1].seq)
        self.assertNotEqual(late[0].text, fetched[-1].text)

    def test_late_copies_reduce_only_log_quota(self):
        def scripted(key, spans, quota, fetch):
            self.assertEqual(quota, 1)
            return fetch(key, *spans[0])

        items = (Answer(REQUESTS[0], "no space", None), Answer(REQUESTS[1], "100%", None))
        policy = Policies(packet_gaps=Mock(side_effect=[((0, 1),), ((0, 2),)]),
                          revise_gaps=Mock(return_value=((1, 2),)),
                          repair_plan=Mock(return_value=(("logs-1", 1), ("disk-2", 1))),
                          repair_packets=scripted, fold_packets=Mock(return_value=items))
        self.assertEqual(play(policy, "repair-late"),
                         ("archive_reads=2 tool_retries=0", "logs-1=no space", "disk-2=100%"))
        policy.revise_gaps.assert_called_once_with(((0, 2),), (0, 0))
        policy.repair_plan.assert_called_once_with(("logs-1", "disk-2"),
                                                   {"logs-1": ((1, 2),), "disk-2": ((0, 1),)}, 2)
        archive = packets(REQUESTS, "ok")
        self.assertEqual(policy.fold_packets.call_args.args[1], tuple(archive[i] for i in (1, 3, 0, 5, 4, 2)))

    def test_late_display_and_nonmaximal_interval_guard(self):
        hook = Mock(side_effect=[((1, 2), (3, 4), (5, 6)), (), ((1, 2), (2, 3))])
        policy = Policies(revise_gaps=hook)
        self.assertEqual(play(policy, "late-middle"), ("missing=[1,2),[3,4),[5,6)",))
        self.assertEqual(play(policy, "late-complete"), ("missing=none",))
        with self.assertRaises(ValueError):
            play(policy, "late-edges")

    def test_shared_budget_blocks_all_archive_reads(self):
        for case, disk in (("repair-over", ((0, 1),)), ("repair-wait", None)):
            policy = Policies(packet_gaps=Mock(side_effect=[disk, ((0, 2),)]),
                              repair_plan=Mock(return_value=None), repair_packets=Mock(), fold_packets=Mock())
            self.assertEqual(play(policy, case), ("archive_reads=0 tool_retries=0", "stopped"))
            policy.repair_plan.assert_called_once_with(("logs-1", "disk-2"),
                                                       {"disk-2": disk, "logs-1": ((0, 2),)},
                                                       2 if case == "repair-over" else 3)
            policy.repair_packets.assert_not_called()
            policy.fold_packets.assert_not_called()

    def test_both_archives_receive_separate_quotas(self):
        def scripted(key, spans, quota, fetch):
            self.assertEqual(spans, ((0, quota),))
            return fetch(key, 0, quota)[:quota]

        items = (Answer(REQUESTS[0], "no space", None), Answer(REQUESTS[1], "100%", None))
        policy = Policies(packet_gaps=Mock(side_effect=[((0, 1),), ((0, 2),)]),
                          repair_plan=Mock(return_value=(("logs-1", 2), ("disk-2", 1))),
                          repair_packets=scripted, fold_packets=Mock(return_value=items))
        self.assertEqual(play(policy, "repair-all"),
                         ("archive_reads=2 tool_retries=0", "logs-1=no space", "disk-2=100%"))
        archive = packets(REQUESTS, "ok")
        self.assertEqual(policy.fold_packets.call_args.args[1], tuple(archive[i] for i in (1, 3, 0, 4, 2)))

    def test_two_missing_packets_rejoin_existing_disk_result(self):
        def scripted(key, spans, budget, fetch):
            self.assertEqual((key, spans, budget), ("logs-1", ((0, 2),), 2))
            rows = fetch(key, 0, 2)
            self.assertEqual([p.seq for p in rows], [0, 1, 0])
            return rows[:2]

        items = (Answer(REQUESTS[0], "no space", None), Answer(REQUESTS[1], "100%", None))
        policy = Policies(packet_gaps=Mock(return_value=((0, 2),)), repair_packets=scripted,
                          fold_packets=Mock(return_value=items))
        self.assertEqual(play(policy, "repair-both"),
                         ("archive_reads=1 tool_retries=0", "logs-1=no space", "disk-2=100%"))
        archive = packets(REQUESTS, "ok")
        self.assertEqual(policy.fold_packets.call_args.args[1], tuple(archive[i] for i in (1, 2, 3, 0, 4)))

    def test_repair_stops_before_delivery(self):
        policy = Policies(packet_gaps=Mock(return_value=((0, 2),)), repair_packets=Mock(return_value=None),
                          fold_packets=Mock())
        self.assertEqual(play(policy, "repair-tight"), ("archive_reads=0 tool_retries=0", "stopped"))
        for case, size in (("repair-empty", 0), ("repair-foreign", 2)):
            def inspect(key, spans, budget, fetch):
                rows = fetch(key, 0, 2)
                self.assertEqual(len(rows), size)
                if rows:
                    self.assertNotEqual(rows[0].key, key)

            policy.repair_packets = inspect
            self.assertEqual(play(policy, case), ("archive_reads=1 tool_retries=0", "stopped"))
        policy.fold_packets.assert_not_called()

    def test_missing_packet_is_replayed_from_archive(self):
        items = (Answer(REQUESTS[0], "no space", None), Answer(REQUESTS[1], "100%", None))
        policy = Policies(packet_gaps=Mock(return_value=((1, 2),)), fold_packets=Mock(return_value=items))
        self.assertEqual(play(policy, "gaps-replay"),
                         ("missing=[1,2)", "restored=1 tool_retries=0", "logs-1=no space", "disk-2=100%"))
        gap = packets(REQUESTS, "gap")
        policy.packet_gaps.assert_called_once_with((gap[0], gap[3]))
        restored = policy.fold_packets.call_args.args[1]
        self.assertEqual(restored[:-1], gap)
        self.assertEqual(restored[-1], packets(REQUESTS, "ok")[4])

    def test_open_and_sparse_streams(self):
        hook = Mock(side_effect=[None, ((0, 3), (4, 10**9)), ()])
        policy = Policies(packet_gaps=hook, fold_packets=Mock())
        self.assertEqual(play(policy, "gaps-open"), ("waiting for terminal packet",))
        self.assertEqual(play(policy, "gaps-sparse"), ("missing=[0,3),[4,1000000000)",))
        self.assertEqual(len(hook.call_args.args[0]), 2)
        with self.assertRaises(ValueError):
            play(policy, "gaps-replay")
        policy.fold_packets.assert_not_called()

    def test_denied_plan_never_reaches_dispatch(self):
        def denied(prepare, dispatch, settle, resume):
            with self.assertRaises(ValueError):
                prepare()

        policy = Policies(collect_slots=Mock(return_value=tuple(Proposal(c.key, "") for c in REQUESTS)),
                          preflight_calls=Mock(side_effect=ValueError), fold_packets=Mock(), multi_turn=denied)
        self.assertEqual(play(policy, "multi-denied"), ("prepare", "tools=0 model=0", "stopped"))
        policy.fold_packets.assert_not_called()

    def test_followup_model_receives_both_results(self):
        def scripted(prepare, dispatch, settle, resume):
            self.assertEqual(prepare(), REQUESTS)
            self.assertEqual(dispatch(REQUESTS), packets(REQUESTS, "timeout"))
            return resume(settle(REQUESTS, packets(REQUESTS, "timeout")))

        items = (Answer(REQUESTS[0], None, "timeout"), Answer(REQUESTS[1], "100%", None))
        policy = Policies(collect_slots=Mock(return_value=tuple(Proposal(c.key, "") for c in REQUESTS)),
                          preflight_calls=Mock(return_value=REQUESTS), fold_packets=Mock(return_value=items),
                          multi_turn=scripted)
        lines = play(policy, "multi-partial")
        self.assertEqual(lines[:2], ("prepare -> dispatch -> settle -> resume", "tools=2 model=1"))
        self.assertIn("日志超时", lines[-1])
        policy.fold_packets.assert_called_once_with(REQUESTS, packets(REQUESTS, "timeout"))

    def test_both_successful_observations_reach_scripted_report(self):
        def successful(prepare, dispatch, settle, resume):
            self.assertEqual(prepare(), REQUESTS)
            self.assertEqual(dispatch(REQUESTS), packets(REQUESTS, "ok"))
            return resume(settle(REQUESTS, packets(REQUESTS, "ok")))

        items = (Answer(REQUESTS[0], "no space", None), Answer(REQUESTS[1], "100%", None))
        policy = Policies(collect_slots=Mock(return_value=tuple(Proposal(c.key, "") for c in REQUESTS)),
                          preflight_calls=Mock(return_value=REQUESTS), fold_packets=Mock(return_value=items),
                          multi_turn=successful)
        self.assertEqual(play(policy, "multi-ok")[-1], "磁盘使用率 100%，日志出现空间不足告警。")

    def test_unplanned_invocation_and_invented_report_rejected(self):
        for hook in (lambda p, d, s, r: d(REQUESTS), lambda p, d, s, r: r(()),
                     lambda p, d, s, r: "made up"):
            policy = Policies(collect_slots=Mock(), preflight_calls=Mock(), fold_packets=Mock(), multi_turn=hook)
            with self.assertRaises(ValueError):
                play(policy, "multi-ok")

    def test_failure_after_dispatch_keeps_tool_count(self):
        def broken(prepare, dispatch, settle, resume):
            self.assertEqual(prepare(), REQUESTS)
            with self.assertRaises(ValueError):
                settle(REQUESTS, dispatch(REQUESTS))

        policy = Policies(collect_slots=Mock(return_value=tuple(Proposal(c.key, "") for c in REQUESTS)),
                          preflight_calls=Mock(return_value=REQUESTS), fold_packets=Mock(side_effect=ValueError),
                          multi_turn=broken)
        self.assertEqual(play(policy, "multi-gap"), ("prepare -> dispatch -> settle", "tools=2 model=0", "stopped"))

    def test_partial_failure_is_visible_without_partial_text(self):
        log, disk = REQUESTS
        hook = Mock(return_value=(Answer(log, None, "timeout"), Answer(disk, "100%", None)))
        lines = play(Policies(fold_packets=hook), "packets-timeout")
        self.assertEqual(lines, ("logs-1 value=None error='timeout'", "disk-2 value='100%' error=None"))
        self.assertEqual(hook.call_args.args[1][-1].kind, "error")
        hook.return_value = (Answer(log, "partial", "timeout"), Answer(disk, "100%", None))
        with self.assertRaises(ValueError):
            play(Policies(fold_packets=hook), "packets-timeout")

    def test_packets_have_distinct_faults(self):
        ok = packets(REQUESTS, "ok")
        self.assertEqual(ok[0], ok[-1])
        self.assertEqual(packets(REQUESTS, "gap"), ok[:4])
        conflict = packets(REQUESTS, "conflict")
        self.assertEqual(conflict[-1].seq, ok[4].seq)
        self.assertNotEqual(conflict[-1].text, ok[4].text)

    def test_entire_plan_checked_before_use(self):
        proposals = (Proposal("c2", "raw1"), Proposal("c1", "raw2"))
        hook = Mock(return_value=CALLS)
        policy = Policies(collect_slots=Mock(return_value=proposals), preflight_calls=hook)
        self.assertEqual(play(policy, "slots-ready"), ("c2 logs cost=2", "c1 disk cost=1"))
        hook.assert_called_once_with(proposals, "db-a", COSTS, 3)
        with self.assertRaises(ValueError):
            play(policy, "slots-budget")
        hook.return_value = CALLS[:1]
        with self.assertRaises(ValueError):
            play(policy, "slots-foreign")
        self.assertEqual(tuple(policy.collect_slots.call_args.args[0]), FOREIGN)

    def test_demo_needs_no_hook(self):
        lines = play(Policies(), "slots-demo")
        self.assertEqual(lines[0], "slot=1 open disk-2")
        self.assertEqual(lines[-1], "slot=0 close")

    def test_stream_is_passed_once_without_preprocessing(self):
        hook = Mock(return_value=(Proposal("a", " x"),))
        self.assertEqual(play(Policies(collect_slots=hook), "slots-full"), ("a  x",))
        stream, cap = hook.call_args.args
        self.assertEqual((tuple(stream), cap), (PARTS, 64))
        self.assertEqual(tuple(stream), ())
        for name in ("slots-cut", "slots-late"):
            hook.side_effect = ValueError("流无效")
            with self.assertRaisesRegex(ValueError, "流无效"):
                play(Policies(collect_slots=hook), name)
            self.assertEqual(tuple(hook.call_args.args[0]), STREAMS[name])
