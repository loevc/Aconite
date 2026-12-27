from unittest import TestCase
from unittest.mock import Mock

from .excerpts import ALERT, LOG, play
from .runtime import Policies


class ExcerptTests(TestCase):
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
