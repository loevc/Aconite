from unittest import TestCase
from unittest.mock import Mock

from .runtime import Policies
from .scheduler import JOBS, play


class SchedulerTests(TestCase):
    def test_snapshot_times(self):
        policy = Policies(heads=Mock(side_effect=[("a1",), ("a1", "b1"), ("a1", "b2")]))
        for case, now, line in (("queue-start", 0, "heads=a1"), ("queue-wait", 3, "heads=a1,b1"),
                                ("queue-expire", 4, "heads=a1,b2")):
            self.assertEqual(play(policy, case)[-1], line)
            policy.heads.assert_called_with(JOBS, now)

    def test_invalid_head_cannot_run(self):
        for keys in (("a1", "a2"), ("b1",), ("b3",), ("other",)):
            with self.assertRaises(ValueError):
                play(Policies(heads=Mock(return_value=keys)), "queue-expire")
