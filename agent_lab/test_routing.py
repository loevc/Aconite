from unittest import TestCase
from unittest.mock import Mock

from .routing import MODELS, TOOLS, play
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
