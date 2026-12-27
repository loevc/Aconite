from unittest import TestCase
from unittest.mock import Mock

from .casework import Finding, RULES, SAMPLES, play
from .runtime import Policies


class CaseworkTests(TestCase):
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
