import unittest
from unittest.mock import Mock

from .report_receipts import DeliveryResolution, receipt_scene
from .runtime import Policies


class ReceiptSceneTests(unittest.TestCase):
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
