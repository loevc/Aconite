import unittest
from unittest.mock import Mock

from .report_receipts import DeliveryResolution, page_scene, receipt_scene
from .runtime import Policies


class ReceiptSceneTests(unittest.TestCase):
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
