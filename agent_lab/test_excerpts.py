from unittest import TestCase
from unittest.mock import Mock

from .excerpts import ALERT, BOTH, LOG, play
from .runtime import Policies


class ExcerptTests(TestCase):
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
