from unittest import TestCase
from unittest.mock import Mock, patch

from .reservation import CHAINS, DONE, FAILED, FOREIGN, PENDING, play, read_pages
from .runtime import Policies


class ReservationTests(TestCase):
    @patch("agent_lab.reservation.run")
    def test_fetch_traces(self, execute):
        for case, cursors, verdicts, final in (
            ("fetch-full", ("start", "p2"), ("partial", "complete"), "recovered=no space"),
            ("fetch-limit", ("start",), ("partial",), "status=unknown"),
            ("fetch-cycle", ("start", "p2"), ("partial", "invalid"), "chain=invalid"),
            ("fetch-zero", (), (), "status=unknown"),
        ):
            with self.subTest(case=case):
                def fixture(fetch, validate, limit):
                    pages = ()
                    for cursor in cursors:
                        pages += (fetch(cursor),)
                        validate(pages)
                    return pages

                result = ("done", "no space") if case == "fetch-full" else ("unknown", None)
                policy = Policies(acquire=Mock(return_value=False), paginate=fixture,
                                  pagechain=Mock(side_effect=verdicts), recover=Mock(return_value=result))
                trace = play(policy, case)
                self.assertIn("fetched=" + ",".join(cursors), trace)
                self.assertEqual(trace[-1], final)
                self.assertEqual(policy.pagechain.call_count, len(cursors))
                self.assertEqual(policy.recover.call_count, int(case != "fetch-cycle"))
        execute.assert_not_called()

    def test_reject_overfetch_and_unchecked_prefix(self):
        def overfetch(fetch, validate, limit):
            validate((fetch("start"),))
            fetch("p2")

        for case, callback in (("fetch-limit", overfetch), ("fetch-full", lambda f, v, n: (f("start"),)),
                               ("fetch-zero", lambda f, v, n: (f("start"),))):
            with self.assertRaises(ValueError):
                read_pages(Policies(paginate=callback, pagechain=Mock(return_value="partial")), case)

    @patch("agent_lab.reservation.run")
    def test_valid_prefix_preserves_empty_page_and_completeness(self, execute):
        for case, verdict, pages, result in (
            ("pages-end", "complete", ((DONE,), ()), ("done", "no space")),
            ("pages-pause", "partial", ((DONE,),), ("unknown", None)),
        ):
            policy = Policies(acquire=Mock(return_value=False), pagechain=Mock(return_value=verdict),
                              recover=Mock(return_value=result))
            trace = play(policy, case)
            policy.pagechain.assert_called_once_with(CHAINS[case])
            policy.recover.assert_called_once_with(("job", "r2", "logs"), pages, verdict == "complete")
            self.assertIn(f"chain={verdict}", trace)
            self.assertIn(f"status={result[0]}", trace)
        execute.assert_not_called()

    @patch("agent_lab.reservation.run")
    def test_invalid_chain_never_reaches_recovery(self, execute):
        for case in ("pages-drift", "pages-loop"):
            policy = Policies(acquire=Mock(return_value=False), pagechain=Mock(return_value="invalid"),
                              recover=Mock())
            self.assertEqual(play(policy, case)[-1], "chain=invalid")
            policy.pagechain.assert_called_once_with(CHAINS[case])
            policy.recover.assert_not_called()
        execute.assert_not_called()

    def test_cannot_claim_complete_for_mixed_or_unfinished_snapshot(self):
        for case in ("pages-drift", "pages-pause", "pages-loop"):
            policy = Policies(acquire=Mock(return_value=False), pagechain=Mock(return_value="complete"),
                              recover=Mock())
            with self.assertRaises(ValueError):
                play(policy, case)
            policy.recover.assert_not_called()

    @patch("agent_lab.reservation.run")
    def test_recovery_reads_snapshot_without_reissuing(self, execute):
        first = (FOREIGN, DONE)
        for case, pages, complete, decision in (
            ("recover-done", (first, (PENDING, DONE)), True, ("done", "no space")),
            ("recover-partial", (first,), False, ("unknown", None)),
            ("recover-clash", (first, (FAILED,)), True, ("conflict", None)),
            ("recover-missing", ((FOREIGN, PENDING),), True, ("unknown", None)),
        ):
            with self.subTest(case=case):
                policy = Policies(acquire=Mock(return_value=False), recover=Mock(return_value=decision))
                trace = play(policy, case)
                policy.recover.assert_called_once_with(("job", "r2", "logs"), pages, complete)
                self.assertEqual(trace[:3], ("owner=A", "tools=", "reconcile"))
                self.assertIn(f"status={decision[0]}", trace)
                self.assertEqual("recovered=no space" in trace, case == "recover-done")
        execute.assert_not_called()

    @patch("agent_lab.reservation.run")
    def test_reject_unsupported_recovery(self, execute):
        for case, decision in (("recover-partial", ("done", "no space")),
                               ("recover-clash", ("done", "no space")),
                               ("recover-missing", ("done", "busy")),
                               ("recover-done", ("unknown", "no space"))):
            with self.assertRaises(ValueError):
                play(Policies(acquire=Mock(return_value=False), recover=Mock(return_value=decision)), case)
        execute.assert_not_called()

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
