from fractions import Fraction
import unittest
from unittest.mock import Mock

from .runtime import Policies
from .shared_outages import Forecast, MENUS, PROFILES, ROUTES, play


class SharedOutageTests(unittest.TestCase):
    def test_fixed_schedules_reserve_full_timeout(self):
        durations = {r.name: r.slowest for r in ROUTES}
        for menu in MENUS:
            end = 110
            for slot in menu:
                self.assertGreaterEqual(slot.start, end)
                end = slot.start + durations[slot.name]
            self.assertLessEqual(end, 130)

    def test_both_forecasts_and_full_bill_reach_choice(self):
        choose = Mock(return_value=None)
        left = Forecast(Fraction(1), Fraction(2))
        right = Forecast(Fraction(4, 5), Fraction(2))
        policy = Policies(launch_window=Mock(return_value=(110, 130)),
                          chain_forecast=Mock(side_effect=[left, right] * len(MENUS)),
                          robust_choice=choose)
        self.assertEqual(play(policy, "robust-both"), ("no qualifying plan",))
        options, budget, floor = choose.call_args.args
        self.assertEqual((budget, floor), (3, Fraction(9, 10)))
        self.assertEqual(options[-1].forecasts, (left, right))
        self.assertEqual(options[-1].bill, 6)

    def test_closed_windows_skip_forecasts(self):
        policy = Policies(launch_window=Mock(return_value=None), chain_forecast=Mock(),
                          robust_choice=Mock(return_value=None))
        play(policy, "robust-split")
        policy.chain_forecast.assert_not_called()
        policy.robust_choice.assert_called_once_with((), 3, Fraction(9, 10))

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
