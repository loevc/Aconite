from unittest import TestCase
from unittest.mock import Mock, patch

from .diagnosis import CAUSES, play
from .runtime import Event, Policies


class DiagnosisTests(TestCase):
    def test_demo_needs_no_completed_lesson(self):
        from .__main__ import lesson_numbers

        self.assertEqual(lesson_numbers("diagnosis-demo"), set())
        policy = Policies(possible=Mock(), panel=Mock(), publish=Mock())
        trace = play(policy, "diagnosis-demo")
        self.assertIn("预录", trace[0])
        self.assertIn("logs → no space  剩余 2 点  候选 storage,quota", trace[3])
        self.assertIn("ambiguous", trace[4])
        self.assertIn("disk → 100%  剩余 0 点  候选 storage", trace[7])
        self.assertIn("publish", trace[8])
        policy.possible.assert_not_called()
        policy.panel.assert_not_called()
        policy.publish.assert_not_called()

    def test_model_finish_evaluates_only_current_observations(self):
        for case, tools, claim, missing, decision in (
            ("diagnose-ok", ("logs", "disk"), "storage", (), "publish"),
            ("diagnose-guess", ("logs",), "storage", ("disk",), "unsupported"),
            ("diagnose-early", ("logs",), "storage", (), "ambiguous"),
            ("diagnose-wrong", ("logs", "disk"), "quota", (), "contradicted"),
        ):
            with self.subTest(case=case):
                names = ("storage",) if len(tools) == 2 else ("storage", "quota")
                policy = Policies(accept=Mock(side_effect=lambda reply, _: reply.content),
                                  decode=Mock(side_effect=(*tools, None)), possible=Mock(return_value=names),
                                  grounding=Mock(return_value=missing), publish=Mock(return_value=decision))
                trace = play(policy, case)
                events, report, required = policy.grounding.call_args.args
                self.assertEqual(tuple(e.tool for e in events), tools)
                self.assertEqual("disk" in report, case != "diagnose-early")
                self.assertEqual(required, {"logs"})
                policy.possible.assert_called_once_with(CAUSES, events)
                policy.publish.assert_called_once_with(claim, names, missing)
                self.assertEqual(trace[-1], f"result={decision}")

    def test_truncated_turn_never_reaches_report(self):
        policy = Policies(accept=Mock(side_effect=['{"tool":"logs"}', ValueError]),
                          decode=Mock(return_value="logs"), possible=Mock(), grounding=Mock(), publish=Mock())
        trace = play(policy, "diagnose-cut")
        self.assertIn("reason=LENGTH", trace[1])
        self.assertEqual(trace[-2:], ("tools=logs", "result=模型回合无效"))
        policy.decode.assert_called_once()
        policy.publish.assert_not_called()

    def test_bad_publish_decision_is_rejected(self):
        policy = Policies(accept=Mock(return_value="sample"), decode=Mock(side_effect=["logs", None]),
                          possible=Mock(return_value=("storage", "quota")), grounding=Mock(return_value=()),
                          publish=Mock(return_value="publish"))
        with self.assertRaisesRegex(ValueError, "唯一"):
            play(policy, "diagnose-early")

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
