from unittest import TestCase
from unittest.mock import Mock

from .excerpts import ALERT, BOTH, LOG, play
from .multiplex import Settlement
from .runtime import Policies


class ExcerptTests(TestCase):
    def report_policy(self, stall=False):
        def script(wanted, limit, fetch, reconcile):
            self.assertEqual((wanted, limit), ((0, 1, 2), 2))
            self.assertEqual(reconcile(*fetch(wanted)).missing, (1,))
            return reconcile(*fetch((1,)))

        first = Settlement(1, 0, (1,), ())
        final = first if stall else Settlement(2, 0, (), LOG)
        return Policies(retry_missing=script, settle_repair=Mock(side_effect=[first, final]),
                        packet_origins=Mock(return_value=((0, 1, "live"), (1, 3, "archive"))),
                        locate_quote=Mock(return_value=(0, 1)), quote_source=Mock(return_value="mixed"),
                        report_claims=Mock(return_value=("disk-full", "unknown")))

    def test_recovered_report_uses_two_sources_and_cumulative_bill(self):
        policy = self.report_policy()
        policy.report_claims.return_value = ("disk-full", "space-alert", "suspect")
        lines = play(policy, "report-restored")
        self.assertEqual(lines[0], "rounds=2 billed=2 source=mixed")
        self.assertIn("需要复核", lines[-1])
        policy.packet_origins.assert_called_once_with(LOG, (LOG[0],), (LOG[2], LOG[1]))
        policy.report_claims.assert_called_once_with("100%", "no space", "mixed")

    def test_incomplete_and_denied_do_not_disclose_alert(self):
        for case in ("report-stall", "report-private", "report-edited"):
            policy = self.report_policy(case == "report-stall")
            policy.quote_source.return_value = None
            if case == "report-edited":
                policy.locate_quote.return_value = None
            lines = play(policy, case)
            self.assertEqual(len(lines), 3)
            self.assertIn("100%", lines[1])
            self.assertIn("不足以判断", lines[2])
            self.assertIsNone(policy.report_claims.call_args.args[2])
            if case == "report-stall":
                self.assertIn("billed=1", lines[0])
                policy.locate_quote.assert_not_called()
            if case == "report-edited":
                policy.packet_origins.assert_not_called()

    def test_private_report_rejects_unsupported_claim(self):
        policy = self.report_policy()
        policy.report_claims.return_value = ("space-alert", "suspect")
        with self.assertRaisesRegex(ValueError, "日志证据"):
            play(policy, "report-private")

    def test_same_quote_with_different_source_permissions(self):
        spans = ((0, 1, "live"), (1, 2, "archive"), (2, 3, "live"))
        policy = Policies(locate_quote=Mock(return_value=(0, 1)), packet_origins=Mock(return_value=spans),
                          quote_source=Mock(side_effect=["mixed", None]))
        self.assertEqual(play(policy, "source-mixed"), ("source=mixed",))
        policy.packet_origins.assert_called_once_with(LOG, (LOG[0], LOG[2]), (LOG[1],))
        policy.quote_source.assert_called_with((0, 1), spans, BOTH)
        self.assertEqual(play(policy, "source-denied"), ("source=denied",))
        policy.quote_source.assert_called_with((0, 1), spans, frozenset({"live"}))

    def test_invalid_quote_short_circuits_attribution(self):
        policy = Policies(locate_quote=Mock(return_value=None), packet_origins=Mock(), quote_source=Mock())
        self.assertEqual(play(policy, "source-live"), ("source=denied",))
        policy.packet_origins.assert_not_called()
        policy.quote_source.assert_not_called()

    def test_demo_preserves_whitespace_and_byte_lengths(self):
        self.assertEqual(play(Policies(), "excerpt-demo"),
                         ("seq=0 bytes=10 text='告警 no '", "seq=1 bytes=5 text='space'",
                          "seq=2 bytes=8 text=' on db-a'"))
        raw = "".join(p.text for p in LOG).encode()
        self.assertEqual(raw[ALERT.start:ALERT.end].decode(), ALERT.text)

    def test_rejected_and_malformed_references(self):
        hook = Mock(side_effect=[(0, 1), None, (1, 1), (1, 0), (True,)])
        policy = Policies(locate_quote=hook)
        self.assertEqual(play(policy, "excerpt-full"), ("refs=0,1",))
        hook.assert_called_once_with(LOG, ALERT)
        self.assertEqual(play(policy, "excerpt-fake"), ("rejected",))
        for _ in range(3):
            with self.assertRaises(ValueError):
                play(policy, "excerpt-full")
