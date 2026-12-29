from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import unittest
from unittest.mock import Mock

from .receipt_store import LostReplyStore, ReceiptStore, dispatch_scene, race_scene, write_scene
from .report_receipts import PageLease, PageRequest, PageState, ScanBatch
from .runtime import Policies


class ReceiptStoreTests(unittest.TestCase):
    def test_dispatch_after_late_page(self):
        def accept(state, name, page):
            self.assertEqual(name, "old")
            self.assertEqual(len(page.items), 3)
            return PageState(state.snapshot, state.issued, state.active, (page,))

        select = Mock(side_effect=[(PageRequest("B", PageLease("s", 2, 4, 15)),), ()])
        reconcile = Mock(return_value="committed")
        policy = Policies(accept_receipt_page=accept, reconcile_receipt_commit=reconcile,
                          select_receipt_dispatch=select)
        self.assertIn("完整", dispatch_scene(policy, "trace-ackdispatch-flow")[0])
        base, batch, observed = reconcile.call_args.args
        self.assertEqual(observed[1].issued, (*base[1].issued, *batch))
        first, last = select.call_args_list
        self.assertEqual(first.args, ("committed", batch, observed[1], 9, frozenset({"C"})))
        self.assertEqual(last.args[3], 15)

    def test_dispatch_rejects_repeated_and_expired_requests(self):
        for index, reason in ((2, "仅 B"), (1, "到期")):
            def stale(status, batch, current, now, attempted):
                return (batch[index],)

            with self.assertRaisesRegex(ValueError, reason):
                dispatch_scene(Policies(select_receipt_dispatch=stale), "trace-ackdispatch-late")

    def test_timeout_leaves_committed_state_visible(self):
        initial = PageState("s", (), (), ())
        next_state = PageState("next", (), (), ())
        store = LostReplyStore(initial)
        with self.assertRaises(TimeoutError):
            store.commit(0, next_state)
        self.assertFalse(store.commit(0, initial))
        self.assertEqual(store.read(), (1, next_state))

    def test_old_version_is_fenced_only_after_other_commit(self):
        check = Mock(side_effect=["pending", "superseded"])
        policy = Policies(reconcile_receipt_commit=check)
        self.assertIn("无法写入", write_scene(policy, "trace-ackwrite-fence")[0])
        first, second = check.call_args_list
        self.assertEqual(first.args[0], first.args[2])
        self.assertEqual(first.args[:2], second.args[:2])
        self.assertEqual(second.args[2][0], 1)
        self.assertEqual(second.args[2][1].active, ("B",))
        check.side_effect = ["superseded"]
        with self.assertRaisesRegex(ValueError, "迟到"):
            write_scene(policy, "trace-ackwrite-fence")

    def test_lost_reply_flows_into_reconciliation(self):
        def attempt(store, prepare, attempts):
            version, state = store.read()
            store.commit(version, prepare(state).state)

        check = Mock(return_value="committed")
        policy = Policies(claim_receipt_batch=attempt, reconcile_receipt_commit=check)
        self.assertIn("仍未知", write_scene(policy, "trace-ackwrite-flow")[0])
        base, requests, observed = check.call_args.args
        self.assertEqual((base[0], observed[0]), (0, 1))
        self.assertEqual(requests, observed[1].issued)
        policy.claim_receipt_batch = Mock(return_value=None)
        with self.assertRaisesRegex(ValueError, "上层核对"):
            write_scene(policy, "trace-ackwrite-flow")

    def test_single_winner_even_when_state_returns_to_original_value(self):
        initial = PageState("s", (), (), ())
        store = ReceiptStore(initial)
        barrier = Barrier(2, timeout=5)

        def compete(name):
            version, state = store.read()
            request = PageRequest(name, PageLease(state.snapshot, 0, 1, 10))
            proposed = PageState("s", (request,), (name,), ())
            barrier.wait()
            return store.commit(version, proposed), proposed

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(compete, ("A", "B")))
        winners = [state for ok, state in results if ok]
        self.assertEqual(len(winners), 1)
        self.assertEqual(store.read(), (1, winners[0]))
        self.assertTrue(store.commit(1, initial))
        self.assertFalse(store.commit(0, winners[0]))
        self.assertEqual(store.read(), (2, initial))

    def test_scripted_interleaving_recomputes_budget(self):
        def replay(store, prepare, attempts):
            self.assertEqual(attempts, 2)
            candidate = prepare(store.read()[1])
            self.assertFalse(store.commit(0, candidate.state))
            return prepare(store.read()[1])

        policy = Policies(claim_receipt_batch=replay)
        lines = race_scene(policy, "trace-ackrace-lost")
        a = PageRequest("A", PageLease("s", 0, 1, 12))
        b = PageRequest("B", PageLease("s", 1, 2, 12))
        policy.reserve_receipt_batch = Mock(side_effect=[
            ScanBatch("fetch", PageState("s", (a,), ("A",), ()), (a,)),
            ScanBatch("exhausted", PageState("s", (b,), ("B",), ())),
        ])
        self.assertEqual(race_scene(policy, "trace-ackrace-flow"), lines)
        first, second = policy.reserve_receipt_batch.call_args_list
        self.assertEqual(first.args[0].issued, ())
        self.assertEqual(second.args[0].issued, (b,))
        self.assertEqual(second.args[2:], (7, 5, 1, ("A",)))

    def test_stale_batch_cannot_escape(self):
        policy = Policies(claim_receipt_batch=lambda store, prepare, n: prepare(store.read()[1]))
        with self.assertRaisesRegex(ValueError, "丢弃"):
            race_scene(policy, "trace-ackrace-lost")
