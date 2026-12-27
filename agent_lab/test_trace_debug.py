from unittest import TestCase
from unittest.mock import Mock

from .runtime import Policies
from .trace_debug import TRACE, Check, play, replay


class TraceDebugTests(TestCase):
    def test_warm_and_cold_are_isolated(self):
        self.assertEqual(replay(TRACE)[-1], Check("e", "refs", "ok"))
        self.assertEqual(replay(TRACE[-1:]), (Check("e", "refs", "refs"),))
        self.assertEqual(replay(TRACE[1:])[-1], Check("e", "refs", "ok"))
        self.assertEqual(replay((TRACE[1], TRACE[-1]))[-1].actual, "refs")
        self.assertEqual(replay(()), ())

    def test_fingerprint_receives_only_reviews(self):
        hook = Mock(return_value=Check("e", "refs", "ok"))
        self.assertEqual(play(Policies(fingerprint=hook), "trace-delayed"), ("first=e refs->ok",))
        hook.assert_called_once_with((Check("d", "amount", "amount"), Check("e", "refs", "ok")))
        self.assertIn("trace-cold e expected=refs actual=refs", play(Policies(), "trace-demo"))
