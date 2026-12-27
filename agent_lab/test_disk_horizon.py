import unittest
from unittest.mock import Mock

from .disk_horizon import GROWING, SERIES, play
from .runtime import Policies


class HorizonTests(unittest.TestCase):
    def test_demo_marks_cleanup_before_second_measurement(self):
        lines = play(Policies(), "tail-demo")
        self.assertIn("reset=True", lines[1])
        self.assertIn("reset=False", lines[2])

    def test_gap_is_preserved_for_policy(self):
        hook = Mock(return_value=GROWING[1:])
        self.assertEqual(play(Policies(stable_tail=hook), "tail-gap"), ("minutes=11,12",))
        hook.assert_called_once_with(SERIES["tail-gap"], 2)
