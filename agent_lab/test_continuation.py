from unittest import TestCase
from unittest.mock import Mock

from .continuation import BIND, EMPTY, Cursor, play
from .recheck import KNOWN, TOOLS
from .runtime import Policies


class ContinuationTests(TestCase):
    def test_pending_and_empty_have_same_cost(self):
        hook = Mock(side_effect=[Cursor(KNOWN, frozenset({"bind"}), 3, pending) for pending in (BIND, None)])
        policy = Policies(replay_probes=hook)
        self.assertEqual(play(policy, "cursor-open")[0], "balance=3 pending=r1")
        hook.assert_called_with(KNOWN, TOOLS, 4, (BIND,))
        self.assertEqual(play(policy, "cursor-empty")[0], "balance=3 pending=-")
        hook.assert_called_with(KNOWN, TOOLS, 4, (BIND, EMPTY))

    def test_demo_and_invalid_history(self):
        self.assertEqual(len(play(Policies(), "cursor-demo")), 3)
        hook = Mock(side_effect=ValueError("回执不匹配"))
        with self.assertRaisesRegex(ValueError, "回执不匹配"):
            play(Policies(replay_probes=hook), "cursor-bad")
        start, receipt = hook.call_args.args[-1]
        self.assertNotEqual(start.ticket, receipt.ticket)
