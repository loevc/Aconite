from unittest import TestCase
from unittest.mock import Mock

from .runtime import Policies
from .scheduler import JOBS
from .withdrawal import STOPS, play


class WithdrawalTests(TestCase):
    def test_snapshot_does_not_mutate_registration(self):
        hook = Mock(side_effect=[(), ("a1", "a2", "a3"), tuple(j.key for j in JOBS)])
        policy = Policies(prune_queue=hook)
        for case, now, expected in (("stop-before", 1, ""), ("stop-arrival", 2, "a1,a2,a3"),
                                    ("stop-deadline", 4, "a1,a2,b1,b2,a3,b3")):
            self.assertEqual(play(policy, case), (f"now={now}", "cancelled=" + expected))
            hook.assert_called_with(JOBS, STOPS, now)

    def test_bad_cancel_keys(self):
        for keys in (["a1"], ("a1", "a1"), ("other",), ([],)):
            with self.assertRaises(ValueError):
                play(Policies(prune_queue=Mock(return_value=keys)), "stop-arrival")
