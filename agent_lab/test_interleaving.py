from unittest import TestCase
from unittest.mock import Mock

from .interleaving import Frame, play, replay
from .runtime import Policies


class InterleavingTests(TestCase):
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
