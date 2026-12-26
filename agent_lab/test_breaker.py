from unittest import TestCase
from unittest.mock import Mock

from .breaker import Circuit, history, play
from .runtime import Policies


class BreakerTests(TestCase):
    def test_audit_samples(self):
        self.assertEqual([s.outcome for s in history()],
                         ["success", "failure", "failure", "success", "denied", "failure"])
        policy = Policies(trip=Mock(side_effect=[True, False]))
        self.assertEqual(play(policy, "trip-logs")[-1], "logs open=True")
        policy.trip.assert_called_once_with(history(), "logs", 10, 5, 3)
        self.assertEqual(play(policy, "trip-disk")[-1], "disk open=False")
        policy.trip.assert_called_with(history(), "disk", 10, 5, 3)

    def test_invalid_trip(self):
        with self.assertRaisesRegex(ValueError, "布尔"):
            play(Policies(trip=Mock(return_value=1)), "trip-logs")

    def test_probe_reservation(self):
        policy = Policies(trip=Mock(return_value=True),
                          admit=Mock(side_effect=["block", "probe", "block", "probe"]))
        self.assertEqual(play(policy, "half-expiry")[-4:],
                         ("12 early block", "13 A probe", "13 B block", "15 C probe"))
        self.assertEqual([c.args for c in policy.admit.call_args_list],
                         [(Circuit(13), 12), (Circuit(13), 13),
                          (Circuit(13, "A", 15), 13), (Circuit(13, "A", 15), 15)])

    def test_closed_circuit(self):
        policy = Policies(trip=Mock(return_value=False), admit=Mock(return_value="call"))
        self.assertEqual(play(policy, "half-race")[-1], "13 B call")
        policy.admit.assert_called_with(Circuit(), 13)

    def test_delayed_callbacks(self):
        held = Circuit(13, "C", 17)
        for case, succeeded, end in (("heal-ok", True, Circuit()), ("heal-fail", False, Circuit(19))):
            policy = Policies(trip=Mock(return_value=True),
                              admit=Mock(side_effect=["block", "probe", "block", "probe"]),
                              settle=Mock(side_effect=[held, end]))
            trace = play(policy, case)
            self.assertEqual([c.args for c in policy.settle.call_args_list],
                             [(held, "A", not succeeded, 16, 3), (held, "C", succeeded, 16, 3)])
            self.assertIn("probe=C", trace[-2])
            self.assertIn(f"until={end.until} probe=None", trace[-1])

    def test_fallback_only_scores_live_observations(self):
        for case, action, choices, expected in (
            ("fallback-healed", "call", ["logs", "disk"], ("status", "logs", "disk")),
            ("fallback-disk", "block", ["disk", None], ("status", "disk")),
            ("fallback-none", "block", [None], ("status",)),
        ):
            end = Circuit() if action == "call" else Circuit(19)
            policy = Policies(trip=Mock(return_value=True),
                              admit=Mock(side_effect=["block", "probe", "block", "probe", action]),
                              settle=Mock(side_effect=[Circuit(13, "C", 17), end]),
                              fallback=Mock(side_effect=choices), grounding=Mock(return_value=()))
            self.assertEqual(play(policy, case)[-2], "live=" + ",".join(expected))
            policy.admit.assert_called_with(end, 17)
            self.assertEqual(tuple(e.tool for e in policy.grounding.call_args.args[0]), expected)

    def test_unavailable_fallback_never_reaches_grading(self):
        for choice in ("disk", "logs", "status", "other"):
            policy = Policies(trip=Mock(return_value=True),
                              admit=Mock(side_effect=["block", "probe", "block", "probe", "block"]),
                              settle=Mock(side_effect=[Circuit(13, "C", 17), Circuit(19)]),
                              fallback=Mock(return_value=choice), grounding=Mock())
            with self.assertRaisesRegex(ValueError, "不可用"):
                play(policy, "fallback-none")
            policy.grounding.assert_not_called()
