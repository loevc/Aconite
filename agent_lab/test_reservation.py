from unittest import TestCase
from unittest.mock import Mock, patch

from .reservation import play
from .runtime import Policies


class ReservationTests(TestCase):
    def test_concurrent_connections_and_fixed_winner(self):
        for case, winner in (("reserve-race", "B"), ("reserve-mismatch", "A")):
            with self.subTest(case=case):
                connections = {}

                def fixture(db, task, request, tool, worker):
                    connections[worker] = (db, tool)
                    if worker != winner:
                        return False
                    db.execute("UPDATE dispatch SET owner = ?", (winner,))
                    return True

                trace = play(Policies(acquire=fixture), case)
                self.assertEqual(trace, (f"owner={winner}", "tools=logs"))
                self.assertIsNot(connections["A"][0], connections["B"][0])
                self.assertEqual(connections["B"][1], "disk" if winner == "A" else "logs")

    @patch("agent_lab.reservation.run")
    def test_existing_reservation_does_not_authorize_replay(self, execute):
        policy = Policies(acquire=Mock(return_value=False))
        self.assertEqual(play(policy, "reserve-restart"), ("owner=A", "tools=", "reconcile"))
        self.assertEqual(policy.acquire.call_count, 2)
        execute.assert_not_called()

    @patch("agent_lab.reservation.run")
    def test_invalid_results_never_dispatch(self, execute):
        for result in (True, False, 1):
            with self.assertRaises(ValueError):
                play(Policies(acquire=Mock(return_value=result)), "reserve-race")
        with self.assertRaisesRegex(ValueError, "授权"):
            play(Policies(acquire=lambda *args: args[-1] == "A"), "reserve-race")
        execute.assert_not_called()
