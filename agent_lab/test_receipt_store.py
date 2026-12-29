from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import unittest
from unittest.mock import Mock

from .receipt_store import ReceiptStore, race_scene
from .report_receipts import PageLease, PageRequest, PageState, ScanBatch
from .runtime import Policies


class ReceiptStoreTests(unittest.TestCase):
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
