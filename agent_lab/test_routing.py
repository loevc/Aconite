from unittest import TestCase
from unittest.mock import Mock

from .routing import MODELS, TOOLS, Quote, play
from .runtime import Policies


class RoutingTests(TestCase):
    def test_prompt_size(self):
        policy = Policies(eligible=Mock(side_effect=[("swift", "steady"), ("steady",)]))
        self.assertEqual(play(policy, "model-short")[-1], "eligible=swift,steady")
        policy.eligible.assert_called_with(MODELS, TOOLS, 80, 20)
        self.assertEqual(play(policy, "model-long")[-1], "eligible=steady")
        policy.eligible.assert_called_with(MODELS, TOOLS, 81, 20)

    def test_invalid_candidates(self):
        for names in (("plain",), ("swift",), ("steady", "steady"), ("other",), []):
            with self.assertRaises(ValueError):
                play(Policies(eligible=Mock(return_value=names)), "model-long")

    def test_quote_inputs(self):
        policy = Policies(eligible=Mock(return_value=("swift", "steady")),
                          shortlist=Mock(side_effect=[("steady",), ()]))
        self.assertEqual(play(policy, "model-cheap")[-1], "ranked=steady")
        policy.shortlist.assert_called_with((Quote("swift", 220, 30), Quote("steady", 120, 80)), 120, 80)
        self.assertEqual(play(policy, "model-tight")[-1], "ranked=")

    def test_reject_unaffordable_route(self):
        for ranked in (("plain",), ("swift",), ("steady",)):
            with self.assertRaises(ValueError):
                play(Policies(eligible=Mock(return_value=("swift", "steady")),
                              shortlist=Mock(return_value=ranked)), "model-tight")
