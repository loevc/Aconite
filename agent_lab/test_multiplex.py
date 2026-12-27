from unittest import TestCase
from unittest.mock import Mock

from .dialogue import CALLS
from .multiplex import COSTS, FOREIGN, PARTS, REQUESTS, STREAMS, Answer, Proposal, packets, play
from .runtime import Policies


class MultiplexTests(TestCase):
    def test_partial_failure_is_visible_without_partial_text(self):
        log, disk = REQUESTS
        hook = Mock(return_value=(Answer(log, None, "timeout"), Answer(disk, "100%", None)))
        lines = play(Policies(fold_packets=hook), "packets-timeout")
        self.assertEqual(lines, ("logs-1 value=None error='timeout'", "disk-2 value='100%' error=None"))
        self.assertEqual(hook.call_args.args[1][-1].kind, "error")
        hook.return_value = (Answer(log, "partial", "timeout"), Answer(disk, "100%", None))
        with self.assertRaises(ValueError):
            play(Policies(fold_packets=hook), "packets-timeout")

    def test_packets_have_distinct_faults(self):
        ok = packets(REQUESTS, "ok")
        self.assertEqual(ok[0], ok[-1])
        self.assertEqual(packets(REQUESTS, "gap"), ok[:4])
        conflict = packets(REQUESTS, "conflict")
        self.assertEqual(conflict[-1].seq, ok[4].seq)
        self.assertNotEqual(conflict[-1].text, ok[4].text)

    def test_entire_plan_checked_before_use(self):
        proposals = (Proposal("c2", "raw1"), Proposal("c1", "raw2"))
        hook = Mock(return_value=CALLS)
        policy = Policies(collect_slots=Mock(return_value=proposals), preflight_calls=hook)
        self.assertEqual(play(policy, "slots-ready"), ("c2 logs cost=2", "c1 disk cost=1"))
        hook.assert_called_once_with(proposals, "db-a", COSTS, 3)
        with self.assertRaises(ValueError):
            play(policy, "slots-budget")
        hook.return_value = CALLS[:1]
        with self.assertRaises(ValueError):
            play(policy, "slots-foreign")
        self.assertEqual(tuple(policy.collect_slots.call_args.args[0]), FOREIGN)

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
