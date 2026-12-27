from unittest import TestCase
from unittest.mock import Mock, patch

from .diagnosis import CAUSES, play
from .runtime import Event, Policies


class DiagnosisTests(TestCase):
    def test_fixed_panel_runs_only_selected_tools(self):
        policy = Policies(panel=Mock(return_value=("logs", "disk")),
                          possible=Mock(return_value=("storage",)))
        self.assertEqual(play(policy, "panel-five"), ("tools=logs,disk", "possible=storage"))
        policy.panel.assert_called_with(CAUSES, (("status", 1), ("logs", 2), ("disk", 3)), 5)
        policy.possible.assert_called_with(CAUSES, (Event("logs", "no space"), Event("disk", "100%")))

    @patch("agent_lab.diagnosis.run")
    def test_infeasible_panel_never_runs(self, execute):
        self.assertEqual(play(Policies(panel=Mock(return_value=None)), "panel-four")[-1], "tools=")
        for plan in (("status", "disk"), ("logs", "disk"), ("logs", "logs"), ("unknown",)):
            with self.assertRaises(ValueError):
                play(Policies(panel=Mock(return_value=plan)), "panel-four")
        execute.assert_not_called()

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

    def test_discount_changes_first_tool_and_next_candidates(self):
        possible = Mock(side_effect=[tuple(c.name for c in CAUSES), ("storage", "deploy"), ("storage",)])
        choose = Mock(side_effect=["disk", "logs", None])
        trace = play(Policies(possible=possible, distinguish=choose), "probe-discount")
        self.assertEqual(trace[-1], "tools=disk,logs")
        self.assertEqual(choose.call_args_list[1].args,
                         ((CAUSES[0], CAUSES[2]), (("status", 2), ("logs", 2)), 2))
        possible.assert_called_with(CAUSES, (Event("disk", "100%"), Event("logs", "no space")))
        self.assertEqual(trace[-2], "left=0 possible=storage")

    def test_probe_budget_and_repeats(self):
        for actions in (["disk", "disk"], ["disk", "logs", "status"], ["other"]):
            policy = Policies(possible=Mock(return_value=("storage", "quota")),
                              distinguish=Mock(side_effect=actions))
            with self.assertRaisesRegex(ValueError, "预算"):
                play(policy, "probe-five")
