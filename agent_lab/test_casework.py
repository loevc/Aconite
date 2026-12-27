from unittest import TestCase
from unittest.mock import Mock

from .casework import Finding, RULES, SAMPLES, play
from .runtime import Policies


class CaseworkTests(TestCase):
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
