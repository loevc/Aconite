from fractions import Fraction
import unittest
from unittest.mock import Mock

from .runtime import Policies
from .shared_outages import PROFILES, ROUTES, play


class SharedOutageTests(unittest.TestCase):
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
