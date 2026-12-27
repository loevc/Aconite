from unittest import TestCase
from unittest.mock import Mock

from .multiplex import PARTS, STREAMS, Proposal, play
from .runtime import Policies


class MultiplexTests(TestCase):
    def test_demo_needs_no_hook(self):
        lines = play(Policies(), "slots-demo")
        self.assertEqual(lines[0], "slot=1 open disk-2")
        self.assertEqual(lines[-1], "slot=0 close")

    def test_stream_is_passed_once_without_preprocessing(self):
        hook = Mock(return_value=(Proposal("a", " x"),))
        self.assertEqual(play(Policies(collect_slots=hook), "slots-full"), ("a  x",))
        stream, cap = hook.call_args.args
        self.assertEqual((tuple(stream), cap), (PARTS, 64))
        self.assertEqual(tuple(stream), ())
        for name in ("slots-cut", "slots-late"):
            hook.side_effect = ValueError("流无效")
            with self.assertRaisesRegex(ValueError, "流无效"):
                play(Policies(collect_slots=hook), name)
            self.assertEqual(tuple(hook.call_args.args[0]), STREAMS[name])
