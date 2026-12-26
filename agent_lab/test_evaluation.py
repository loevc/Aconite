from unittest import TestCase
from unittest.mock import Mock

from .evaluation import EARLY, FREE, RULES, collect, play
from .runtime import Policies


class EvaluationTests(TestCase):
    def test_order_traces(self):
        scorer = Mock(side_effect=[(), RULES[:1]])
        policy = Policies(violations=scorer, allow=Mock(return_value=False))
        self.assertEqual(play(policy, "order-free")[-1], "violations=()")
        self.assertEqual(play(policy, "order-early")[-1], f"violations={RULES[:1]}")
        self.assertEqual([tuple(e.tool for e in c.args[0]) for c in scorer.call_args_list],
                         [FREE, EARLY])
        policy.allow.assert_not_called()

    def test_invalid_script_and_grade(self):
        with self.assertRaises(ValueError):
            collect(("unknown",))
        with self.assertRaises(ValueError):
            play(Policies(violations=Mock(return_value=(("x", "y"),))), "order-free")
