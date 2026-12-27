from unittest import TestCase
from unittest.mock import Mock

from .diagnosis import CAUSES, play
from .runtime import Event, Policies


class DiagnosisTests(TestCase):
    def test_same_scene_different_evidence(self):
        check = Mock(side_effect=[("storage", "quota"), ("storage",), ()])
        policy = Policies(possible=check)
        pair = (Event("status", "stopped"), Event("logs", "no space"))
        self.assertEqual(play(policy, "cause-pair")[-1], "possible=storage,quota")
        check.assert_called_with(CAUSES, pair)
        self.assertEqual(play(policy, "cause-full")[-1], "possible=storage")
        check.assert_called_with(CAUSES, pair + (Event("disk", "100%"),))
        self.assertEqual(play(policy, "cause-open")[-1], "possible=")
        check.assert_called_with(CAUSES[1:], pair + (Event("disk", "100%"),))

    def test_solution_cannot_introduce_unlisted_cause(self):
        with self.assertRaises(ValueError):
            play(Policies(possible=Mock(return_value=("storage",))), "cause-open")
