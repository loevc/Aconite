import unittest
from dataclasses import replace
from unittest.mock import Mock

from .report_receipts import (DeliveryResolution, PageLease, PageRequest, ScanBatch, ScanDecision,
                              cap_scene, gap_scene, lease_scene,
                              page_scene, receipt_scene, timer_scene)
from .runtime import Policies


class ReceiptSceneTests(unittest.TestCase):
    def test_empty_pages_do_not_refund_calls(self):
        def register(state, decision, now, ttl, limit, ids):
            self.assertEqual((ttl, limit, state.active), (5, 3, ()))
            self.assertEqual(len(state.issued), now - 4)
            if now == 7:
                return ScanBatch("exhausted", state)
            request = PageRequest(ids[0], PageLease("s", 0, 2, now + 5))
            pending = replace(state, issued=(*state.issued, request), active=ids)
            return ScanBatch("fetch", pending, (request,))

        policy = Policies(reserve_receipt_batch=register)
        lines = cap_scene(policy, "trace-ackcap-empty")
        self.assertIn("停止", lines[-1])
        policy.schedule_receipt_scan = Mock(return_value=ScanDecision("fetch", ranges=((0, 2),)))
        policy.plan_receipt_gaps = Mock()
        policy.accept_receipt_page = Mock(side_effect=lambda s, name, page: replace(s, active=()))
        self.assertEqual(cap_scene(policy, "trace-ackcap-flow"), lines)
        self.assertEqual(policy.schedule_receipt_scan.call_count, 3)
        self.assertEqual([c.args[1] for c in policy.accept_receipt_page.call_args_list], ["R1", "R2"])
        policy.accept_receipt_page.side_effect = lambda s, name, page: replace(s, issued=(), active=())
        with self.assertRaisesRegex(ValueError, "查询历史"):
            cap_scene(policy, "trace-ackcap-flow")

    def test_reject_premature_exhaustion(self):
        policy = Policies(reserve_receipt_batch=lambda s, *args: ScanBatch("exhausted", s))
        with self.assertRaisesRegex(ValueError, "登记"):
            cap_scene(policy, "trace-ackcap-empty")

    def test_overlap_blocks_first_timer(self):
        def schedule(state, total, now, width, budget, plan):
            leases = tuple(r.lease for r in state.issued)
            self.assertEqual(plan("s", total, state.pages, leases, 10, width, budget), ())
            self.assertEqual(plan("s", total, state.pages, leases, 15, width, budget), ((1, 3),))
            return ScanDecision("wait", 15)

        policy = Policies(schedule_receipt_scan=schedule)
        self.assertIn("15", timer_scene(policy, "trace-acktimer-overlap")[0])
        policy.schedule_receipt_scan = Mock(return_value=ScanDecision("wait", 10))
        with self.assertRaisesRegex(ValueError, "提前唤醒"):
            timer_scene(policy, "trace-acktimer-overlap")

    def test_short_page_preempts_timer(self):
        def accept(state, name, page):
            self.assertEqual(name, "B")
            return replace(state, active=("A",), pages=(*state.pages, page))

        schedule = Mock(side_effect=[ScanDecision("wait", 15), ScanDecision("fetch", ranges=((3, 4),))])
        plan = Mock()
        policy = Policies(schedule_receipt_scan=schedule, plan_receipt_gaps=plan, accept_receipt_page=accept)
        self.assertIn("立即", timer_scene(policy, "trace-acktimer-flow")[0])
        before, after = schedule.call_args_list
        self.assertEqual(before.args[1:], (4, 8, 2, 1, plan))
        self.assertEqual(after.args[1:], (4, 9, 2, 1, plan))
        self.assertEqual(after.args[0].active, ("A",))
        schedule.side_effect = [ScanDecision("wait", 15)] * 2
        with self.assertRaisesRegex(ValueError, "立即补查"):
            timer_scene(policy, "trace-acktimer-flow")

    def test_late_and_duplicate_page_have_different_lease_effects(self):
        def replay(state, request_id, page):
            if request_id == "R1":
                self.assertEqual(state.active, ("R2",))
                return replace(state, pages=(*state.pages, page))
            self.assertEqual(request_id, "R2")
            self.assertEqual(state.pages[1], page)
            return replace(state, active=())

        plan = Mock(side_effect=[(), ((4, 6),)])
        policy = Policies(accept_receipt_page=replay, plan_receipt_gaps=plan)
        self.assertTrue(lease_scene(policy, "trace-acklease-flow"))
        before, after = plan.call_args_list
        self.assertEqual(before.args[2], after.args[2])
        self.assertEqual(before.args[3][0].expires, 20)
        self.assertEqual(after.args[3], ())
        self.assertTrue(lease_scene(policy, "trace-acklease-late"))

    def test_late_page_cannot_cancel_replacement(self):
        def wrong(state, request_id, page):
            return replace(state, pages=(*state.pages, page), active=())

        with self.assertRaisesRegex(ValueError, "接手者"):
            lease_scene(Policies(accept_receipt_page=wrong), "trace-acklease-late")

    def test_overlap_disagreement_is_detected(self):
        def conflict(state, request_id, page):
            if request_id == "R1":
                return replace(state, pages=(*state.pages, page))
            self.assertEqual(state.pages[1].offset, page.offset)
            self.assertNotEqual(state.pages[1].items[1], page.items[1])
            raise ValueError("冲突")

        lines = lease_scene(Policies(accept_receipt_page=conflict), "trace-acklease-conflict")
        self.assertIn("位置 3", lines[0])

    def test_gap_lease_expires_between_plans(self):
        plan = Mock(side_effect=[((2, 3), (8, 11)), ((11, 12),), ((3, 6), (11, 12))])
        self.assertTrue(gap_scene(Policies(plan_receipt_gaps=plan), "trace-ackgap-expire"))
        first, before, after = plan.call_args_list
        self.assertEqual([page.offset for page in first.args[2]], [6, 0])
        self.assertEqual(before.args[2], after.args[2])
        self.assertEqual((before.args[4], after.args[4]), (9, 10))
        with self.assertRaisesRegex(ValueError, "在途区间"):
            gap_scene(Policies(plan_receipt_gaps=Mock(return_value=((2, 5),))), "trace-ackgap-budget")

    def test_gap_flow_tail_arrives_before_middle(self):
        plan = Mock(side_effect=[((2, 3), (8, 11)), ((11, 12),), ((3, 6), (11, 12)), ()])
        resolve = Mock(return_value=DeliveryResolution("sent", "m-42"))

        def assemble(key, snapshot, total, pages, callback):
            self.assertEqual((snapshot, total), ("v", 12))
            self.assertIs(callback, resolve)
            self.assertEqual(pages[4].items[0].state, "sent")
            if len(pages) == 5:
                return DeliveryResolution("wait")
            self.assertEqual(pages[5].offset, 3)
            items = tuple(item for i in (1, 2, 5, 0, 3, 4) for item in pages[i].items)
            self.assertEqual(len(items), total)
            return callback(key, items)

        policy = Policies(plan_receipt_gaps=plan, assemble_receipts=assemble, resolve_delivery=resolve)
        self.assertIn("m-42", gap_scene(policy, "trace-ackgap-flow")[0])
        resolve.assert_called_once()
        self.assertEqual(plan.call_count, 4)

    def test_gap_is_not_filled_by_old_snapshot(self):
        assemble = Mock(return_value=DeliveryResolution("wait"))
        self.assertTrue(page_scene(Policies(assemble_receipts=assemble), "trace-ackpage-gap"))
        _, snapshot, total, pages, _ = assemble.call_args.args
        self.assertEqual(total, 4)
        self.assertEqual([p.offset for p in pages if p.snapshot == snapshot], [1, 0, 0])
        self.assertEqual(pages[-1].offset, 3)
        self.assertNotEqual(pages[-1].snapshot, snapshot)

    def test_overlap_conflict_after_complete_coverage(self):
        def replay(key, snapshot, total, pages, resolve):
            if pages[-1].offset == 1:
                self.assertNotEqual(pages[0].items[1], pages[-1].items[0])
                return DeliveryResolution("review")
            self.assertEqual(pages[1], pages[-1])
            return resolve(key, pages[1].items + pages[0].items[1:] + pages[2].items)

        self.assertTrue(page_scene(Policies(assemble_receipts=replay), "trace-ackpage-overlap"))

    def test_business_conflict_is_only_checked_after_tail_arrives(self):
        def replay(key, snapshot, total, pages, resolve):
            if len(pages) == 2:
                return DeliveryResolution("wait")
            tail, middle, head = pages
            return resolve(key, head.items + middle.items[1:] + tail.items)

        resolve = Mock(return_value=DeliveryResolution("review"))
        policy = Policies(assemble_receipts=replay, resolve_delivery=resolve)
        self.assertTrue(page_scene(policy, "trace-ackpage-flow"))
        resolve.assert_called_once()
        self.assertEqual([r.state for r in resolve.call_args.args[1]], ["sent", "pending", "sent", "rejected"])
        with self.assertRaisesRegex(ValueError, "裁决时机"):
            page_scene(Policies(assemble_receipts=Mock(return_value=DeliveryResolution("sent", "m"))),
                       "trace-ackpage-gap")

    def test_missing_and_rejected_are_distinct(self):
        wait = DeliveryResolution("wait")
        resolve = Mock(side_effect=[wait, wait, DeliveryResolution("regenerate")])
        self.assertTrue(receipt_scene(Policies(resolve_delivery=resolve), "trace-ackcheck-gap"))
        first, second, third = resolve.call_args_list
        self.assertEqual(first.args[1], ())
        self.assertNotEqual(second.args[1][1].attempt.room, second.args[0].room)
        self.assertEqual([r.state for r in third.args[1]], ["rejected", "pending", "rejected"])

    def test_conflicting_terminal_receipts_cannot_be_ignored(self):
        resolve = Mock(return_value=DeliveryResolution("review"))
        self.assertTrue(receipt_scene(Policies(resolve_delivery=resolve), "trace-ackcheck-conflict"))
        self.assertEqual(resolve.call_count, 2)
        resolve.return_value = DeliveryResolution("sent", "m-42")
        with self.assertRaisesRegex(ValueError, "终态证据"):
            receipt_scene(Policies(resolve_delivery=resolve), "trace-ackcheck-conflict")

    def test_commit_before_timeout_and_delayed_visibility(self):
        def replay(load, render, gateway, attempts):
            snapshot = load()
            gateway(snapshot.revision, render(snapshot.report))

        resolve = Mock(side_effect=[DeliveryResolution("wait"), DeliveryResolution("sent", "m-42")])
        policy = Policies(resolve_delivery=resolve, deliver_report=replay)
        self.assertIn("m-42", receipt_scene(policy, "trace-ackcheck-flow")[0])
        sent, pending, duplicate = resolve.call_args.args[1]
        self.assertEqual(sent, duplicate)
        self.assertEqual(pending.state, "pending")

        def resend(load, render, gateway, attempts):
            with self.assertRaises(TimeoutError):
                replay(load, render, gateway, attempts)
            replay(load, render, gateway, attempts)

        with self.assertRaisesRegex(ValueError, "重发"):
            receipt_scene(Policies(resolve_delivery=resolve, deliver_report=resend), "trace-ackcheck-flow")
