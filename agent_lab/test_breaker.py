from unittest import TestCase
from unittest.mock import Mock

from .breaker import history, play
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
