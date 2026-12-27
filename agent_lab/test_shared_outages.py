from fractions import Fraction
import unittest
from unittest.mock import Mock

from .runtime import Policies
from .shared_outages import Forecast, PROFILES, ROUTES, play


class SharedOutageTests(unittest.TestCase):
    def test_chain_uses_the_requested_profile(self):
        def inspect(names, costs, lookup):
            self.assertEqual(names, ("mirror", "relay"))
            self.assertEqual(costs["relay"], 2)
            lookup(frozenset({"mirror"}), "relay")
            return Forecast(Fraction(4, 5), Fraction(2))

        hook = Mock(return_value=Fraction(3, 5))
        policy = Policies(after_timeout=hook, chain_forecast=inspect)
        self.assertEqual(play(policy, "chain-cheap"), ("success=4/5 expected_cost=2",))
        hook.assert_called_once_with(PROFILES["shared"], frozenset({"mirror"}), "relay")

    def test_probability_requires_exact_fraction(self):
        policy = Policies(after_timeout=Mock(return_value=0.5))
        with self.assertRaisesRegex(ValueError, "Fraction"):
            play(policy, "outage-reverse")

    def test_marginal_rates_match_original_routes(self):
        for worlds in PROFILES.values():
            total = sum(w.weight for w in worlds)
            for route in ROUTES:
                hits = sum(w.weight for w in worlds if route.name in w.online)
                self.assertEqual(100 * hits, total * route.success)

    def test_demo_shows_total_outage(self):
        self.assertIn("shared x1 online=none", play(Policies(), "outage-demo"))

    def test_zero_and_impossible_are_distinct(self):
        hook = Mock(side_effect=[Fraction(0), None])
        policy = Policies(after_timeout=hook)
        self.assertEqual(play(policy, "outage-shared"), ("mirror success=0",))
        hook.assert_called_once_with(PROFILES["shared"], frozenset({"direct"}), "mirror")
        self.assertEqual(play(policy, "outage-impossible"), ("impossible history",))
