from unittest import TestCase
from unittest.mock import Mock, patch

from .casework import FULL, STOPPED, Finding, RULES, SAMPLES, play
from .runtime import Policies


class CaseworkTests(TestCase):
    def test_demo_uses_actual_attempts_and_skips_learner_hooks(self):
        policy = Policies(orchestrate=Mock(), evaluate=Mock(), target=Mock())
        lines = play(policy, "ticket-demo")
        self.assertIn("  调用 status,logs,disk，剩余 0 点", lines)
        self.assertIn("  调用 status,disk，剩余 2 点", lines)
        self.assertEqual(lines.count("  [2] disk → 100%"), 2)
        self.assertEqual(lines.count("  logs → 超时"), 1)
        self.assertEqual(lines[2:5], ("  [1] status → stopped", "  logs → 超时", "  [2] disk → 100%"))
        policy.orchestrate.assert_not_called()
        policy.evaluate.assert_not_called()
        policy.target.assert_not_called()

    def test_timeout_spends_points_but_not_an_observation_index(self):
        pair = Finding("pending", ("logs", "disk"), ())
        disk = Finding("pending", ("disk",), ())
        logs = Finding("pending", ("logs",), ())
        both = Finding("supported", (), (1, 2))

        def script(prices, budget, plan, probe):
            plan((), 6, frozenset(prices))
            self.assertEqual(probe("status"), STOPPED)
            plan((STOPPED,), 5, frozenset({"logs", "disk"}))
            self.assertIsNone(probe("logs"))
            plan((STOPPED,), 3, frozenset({"disk"}))
            self.assertEqual(probe("disk"), FULL)
            plan((STOPPED, FULL), 0, frozenset())
            return 1

        initial = [Finding("pending", tuple(e.tool for e in rule.requires), ()) for rule in RULES]
        policy = Policies(evaluate=Mock(side_effect=initial + [pair, disk, logs] * 2 + [logs, both, logs]),
                          target=Mock(side_effect=[0, 0, 1, 1]), orchestrate=script)
        trace = play(policy, "ticket-timeout")
        self.assertEqual(trace[-3:], ("logs 超时，剩余 3 点", "[2] disk → 100%，剩余 0 点",
                                     "停服且磁盘已满，原因待查 [1,2]"))

    @patch("agent_lab.casework.run")
    def test_runtime_rejects_fabricated_evidence_and_unauthorized_calls(self, execute):
        for script in (lambda p, b, plan, probe: probe("logs"),
                       lambda p, b, plan, probe: plan((STOPPED,), b, frozenset(p)),
                       lambda p, b, plan, probe: plan((), b + 1, frozenset(p)),
                       lambda p, b, plan, probe: 0):
            with self.assertRaises(ValueError):
                play(Policies(orchestrate=script), "ticket-private")
        execute.assert_not_called()

    def test_no_budget_for_complete_rule(self):
        policy = Policies(evaluate=Mock(return_value=Finding("pending", ("status", "logs"), ())),
                          target=Mock(return_value=None),
                          orchestrate=lambda p, b, plan, probe: plan((), b, frozenset(p)))
        self.assertEqual(play(policy, "ticket-empty")[-1], "证据不足，转人工复核")

    def test_scoped_price_table(self):
        both = Finding("pending", ("logs", "disk"), ())
        disk = Finding("pending", ("disk",), ())
        logs = Finding("pending", ("logs",), ())
        policy = Policies(evaluate=Mock(side_effect=[both, disk, logs]), target=Mock(return_value=1))
        self.assertEqual(play(policy, "target-private")[-1], "missing=('disk',)")
        policy.target.assert_called_once_with((both, disk, logs), {"status": 1, "disk": 3}, 5)

    def test_invalid_target_cannot_start(self):
        for case, index in (("target-limited", 0), ("target-private", 0), ("target-full", False)):
            policy = Policies(evaluate=Mock(return_value=Finding("pending", ("logs", "disk"), ())),
                              target=Mock(return_value=index))
            with self.assertRaises(ValueError):
                play(policy, case)

    def test_citations_follow_rule_order(self):
        evaluate = Mock(return_value=Finding("supported", (), (2, 3, 1)))
        trace = play(Policies(evaluate=evaluate), "rule-supported")
        self.assertEqual(trace[-1], "citations=(2, 3, 1)")
        evaluate.assert_called_once_with(RULES[0], SAMPLES["rule-supported"])

    def test_reject_superseded_or_invalid_evidence(self):
        for citations in ((1, 2, 3), (1, 2, 4), (0,), (True,), (5,)):
            policy = Policies(evaluate=Mock(return_value=Finding("supported", (), citations)))
            with self.assertRaises(ValueError):
                play(policy, "rule-corrected")
