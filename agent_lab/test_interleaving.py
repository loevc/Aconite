from itertools import permutations
from unittest import TestCase
from unittest.mock import Mock, call

from .interleaving import Frame, RunResult, Summary, play, replay
from .runtime import Policies


class InterleavingTests(TestCase):
    def test_two_worker_baseline(self):
        runs = [replay(order) for order in set(permutations("RRSSUQ"))]
        self.assertEqual(len(runs), 180)
        self.assertEqual(sum(any(f.served not in (None, f.epoch) for f in run) for run in runs), 22)
        self.assertEqual(sum(any(f.served == f.epoch for f in run) for run in runs), 46)

    def test_disabled_cache_loses_both_hits(self):
        orders = tuple(sorted({"".join(p) for p in permutations("RRUQ")}))
        summary = Mock(return_value=Summary(1, 0, 0, 2, "RRQU"))
        observations = {"QRUR": (4, None), "RQUR": (4, None), "RUQR": (4, None), "RURQ": (3, 4)}
        answers = [item for key in orders for item in (observations.get(key, (None, None)), (None, None))]
        policy = Policies(interleave=Mock(return_value=orders), stale_steps=Mock(side_effect=answers),
                          race_summary=summary)
        self.assertEqual(play(policy, "race-block"),
                         ("orders=12 fixed=1 dirty=0 wrong=0 lost=2 witness=RRQU",))
        rows = summary.call_args.args[0]
        self.assertEqual([k for k, old, new in rows if old.stale_read], ["RURQ"])
        self.assertEqual([k for k, old, new in rows if old.valid_hit], ["RRQU", "URRQ"])
        self.assertTrue(all(new == RunResult(None, None, False) for k, old, new in rows))
        self.assertEqual(policy.stale_steps.call_count, 24)

    def test_independent_workers_preserve_newer_cache(self):
        guard = Mock(side_effect=[True, False])
        lines = play(Policies(admit_write=guard), "guard-peer")
        self.assertEqual(guard.call_args_list, [call(1, 1, None), call(0, 1, 1)])
        self.assertEqual(lines[-2:], ("R skip cache=1 served=None", "Q lookup cache=1 served=1"))
        self.assertEqual(replay("RUSSRQ")[-1].served, 0)

    def test_zero_epoch_and_guard_type(self):
        guard = Mock(side_effect=[True, False])
        self.assertEqual(replay("RSSRQ", guard)[-1].served, 0)
        self.assertEqual(guard.call_args_list, [call(0, 0, None), call(0, 0, 0)])
        with self.assertRaises(ValueError):
            replay("RR", Mock(return_value=1))

    def test_observer_receives_full_history(self):
        hook = Mock(side_effect=[(4, None), (3, 4), (None, None)])
        for case, order, expected in (("stale-hidden", "RUQR", "4 stale_read=None"),
                                      ("stale-seen", "RURQ", "3 stale_read=4"),
                                      ("stale-clean", "RRQU", "None stale_read=None")):
            self.assertEqual(play(Policies(stale_steps=hook), case), (f"{order} stale_cache={expected}",))
            hook.assert_called_with(replay(order))

    def test_impossible_step_rejected(self):
        for bad in ((0, None), (None, 5), (True, 3), ()):
            with self.assertRaises(ValueError):
                play(Policies(stale_steps=Mock(return_value=bad)), "stale-seen")

    def test_race_reproduces_without_threads(self):
        self.assertEqual(replay("RURQ")[-1], Frame("lookup", 1, 0, 0))
        self.assertEqual(replay("RRUQ")[-1], Frame("lookup", 1, None, None))
        self.assertEqual(replay("URRQ")[-1], Frame("lookup", 1, 1, 1))
        self.assertEqual(len(play(Policies(), "weave-demo")), 8)

    def test_schedule_contract(self):
        orders = ("RRU", "RUR", "URR")
        hook = Mock(return_value=orders)
        self.assertEqual(play(Policies(interleave=hook), "weave-two"), orders)
        hook.assert_called_once_with({"R": 2, "U": 1})
        for bad in (orders[:-1], orders[::-1], ("RRU",) * 3, ("RRU", "RUR", "UUU")):
            hook.return_value = bad
            with self.assertRaises(ValueError):
                play(Policies(interleave=hook), "weave-two")
