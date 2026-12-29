from dataclasses import replace
import unittest
from unittest.mock import Mock

from .receipt_run import receipt_run_scene
from .report_receipts import (DeliveryResolution, PageLease, PageRequest, ScanBatch, ScanDecision)
from .runtime import Policies


class ReceiptRunTests(unittest.TestCase):
    def test_checkpoint_order_and_restart(self):
        def replay(start, selected, save, fetch, accept):
            a, b = selected
            save(replace(start, attempted=frozenset("A")))
            partial = accept(start.state, "A", fetch(a))
            save(replace(start, state=partial, attempted=frozenset("A")))
            end = replace(start, state=partial, attempted=frozenset("AB"))
            save(end)
            with self.assertRaises(TimeoutError):
                fetch(b)
            return end

        policy = Policies(run_receipt_batch=replay)
        short = receipt_run_scene(policy, "trace-ackrun-timeout")
        batch = (PageRequest("A", PageLease("s", 0, 1, 12)), PageRequest("B", PageLease("s", 1, 2, 12)))

        def claim(store, prepare, attempts):
            version, state = store.read()
            candidate = prepare(state)
            self.assertTrue(store.commit(version, candidate.state))
            return candidate

        def reserve(state, decision, now, ttl, limit, ids):
            self.assertEqual((now, ttl, limit, ids), (7, 5, 2, ("A", "B")))
            self.assertEqual(decision.ranges, ((0, 1), (1, 2)))
            return ScanBatch("fetch", replace(state, issued=batch, active=ids), batch)

        def accept(state, name, page):
            self.assertEqual(name, state.active[0])
            return replace(state, active=state.active[1:], pages=(*state.pages, page))

        policy.claim_receipt_batch = claim
        policy.reserve_receipt_batch = reserve
        policy.plan_receipt_gaps = Mock()
        policy.schedule_receipt_scan = Mock(return_value=ScanDecision("fetch", ranges=((0, 1), (1, 2))))
        policy.reconcile_receipt_commit = Mock(return_value="committed")
        policy.select_receipt_dispatch = Mock(side_effect=[batch, ()])
        policy.accept_receipt_page = accept
        policy.resolve_delivery = Mock()
        policy.assemble_receipts = Mock(return_value=DeliveryResolution("sent", "m7"))
        lines = receipt_run_scene(policy, "trace-ackrun-flow")
        self.assertEqual(lines[:-1], short)
        self.assertIn("m7", lines[-1])
        self.assertIs(policy.schedule_receipt_scan.call_args.args[-1], policy.plan_receipt_gaps)
        self.assertEqual(policy.select_receipt_dispatch.call_args.args[-1], frozenset("AB"))
        key, snapshot, total, pages, resolve = policy.assemble_receipts.call_args.args
        self.assertEqual((snapshot, total), ("s", 2))
        self.assertIs(resolve, policy.resolve_delivery)
        self.assertEqual([p.items[0].state for p in pages], ["pending", "sent"])
        self.assertTrue(all(p.items[0].attempt == key for p in pages))

    def test_missing_checkpoint_is_detected(self):
        policy = Policies(run_receipt_batch=lambda start, *args: start)
        with self.assertRaisesRegex(ValueError, "保存编号"):
            receipt_run_scene(policy, "trace-ackrun-timeout")
