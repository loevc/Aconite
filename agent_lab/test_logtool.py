from unittest import TestCase
from unittest.mock import Mock

from .logtool import BASE, GRANT, LOGS, Log, Query, Scope, play, scan
from .runtime import Policies


class LogToolTests(TestCase):
    def test_negative_evidence_requires_time_and_page_coverage(self):
        for case, minutes, count, code, verdict in (
            ("find-hit", 5, 1, "STOP", "found"),
            ("find-open", 3, 2, "ERROR", "unknown"),
            ("find-clipped", 5, 3, "ERROR", "unknown"),
            ("find-absent", 3, 3, "ERROR", "absent"),
        ):
            with self.subTest(case=case):
                pages = ((LOGS[6], LOGS[4]), (LOGS[2], LOGS[1]), ())
                policy = Policies(arguments=Mock(return_value=Query("api", minutes, 2)),
                                  scope=Mock(return_value=Scope("api", 7, 10, 2)),
                                  scanlogs=Mock(side_effect=pages), absence=Mock(return_value=verdict))
                self.assertEqual(play(policy, case)[-1], f"{code}={verdict}")
                self.assertEqual(policy.scanlogs.call_count, count)
                policy.absence.assert_called_once_with(sum(pages[:count], ()), code, minutes == 3, count == 3)

    def test_unfinished_search_cannot_claim_absence(self):
        policy = Policies(arguments=Mock(return_value=Query("api", 3, 2)),
                          scope=Mock(return_value=Scope("api", 7, 10, 2)),
                          scanlogs=Mock(side_effect=[(LOGS[6], LOGS[4]), (LOGS[2], LOGS[1])]),
                          absence=Mock(return_value="absent"))
        with self.assertRaisesRegex(ValueError, "证据不足"):
            play(policy, "find-open")

    def test_late_insert_and_cursor(self):
        history = []
        scope = Scope("api", 7, 10, 2)
        pages = iter(((LOGS[6], LOGS[4]), (LOGS[2], LOGS[1]), ()))

        def fixture(db, window, watermark, cursor):
            history.append((db.execute("SELECT max(seq) FROM logs").fetchone()[0], watermark, cursor))
            return next(pages)

        policy = Policies(arguments=Mock(return_value=Query("api", 5, 2)),
                          scope=Mock(return_value=scope), scanlogs=fixture)
        self.assertEqual(play(policy, "scan-late")[-1], "seq=7,5,3,2")
        self.assertEqual(history, [(7, 7, None), (8, 7, (9, 5)), (8, 7, (7, 2))])

    def test_bad_page_cannot_escape_scope(self):
        for page in ((LOGS[3],), (LOGS[0],), (LOGS[5],), (LOGS[2], LOGS[2]),
                     (Log(8, "api", 8, "LATE"),), (LOGS[2], LOGS[6])):
            with self.assertRaises(ValueError):
                scan(Policies(scanlogs=Mock(return_value=page)), "scan-first", Scope("api", 7, 10, 2))

    def test_window_is_bound_to_runtime_grant(self):
        query = Query("api", 5, 2)
        policy = Policies(arguments=Mock(return_value=query),
                          scope=Mock(side_effect=[Scope("api", 7, 10, 2), None]))
        self.assertEqual(play(policy, "scope-clipped")[-1], "window=[7,10) limit=2 clipped=True")
        policy.scope.assert_called_once_with(query, GRANT, 10)
        self.assertEqual(play(policy, "scope-empty")[-1], "scope=denied")
        policy.scope.assert_called_with(query, GRANT, 17)

    def test_invalid_or_rejected_scope(self):
        policy = Policies(arguments=Mock(side_effect=ValueError), scope=Mock())
        self.assertEqual(play(policy, "scope-service"), ("arguments=rejected",))
        policy.scope.assert_not_called()
        for scope in (Scope("api", 5, 10, 2), Scope("api", 7, 11, 2),
                      Scope("api", 7, 10, 3), Scope("worker", 7, 10, 2)):
            with self.assertRaisesRegex(ValueError, "范围"):
                play(Policies(arguments=Mock(return_value=Query("api", 5, 2)),
                              scope=Mock(return_value=scope)), "scope-clipped")

    def test_arguments_are_isolated(self):
        policy = Policies(arguments=Mock(return_value=Query("api", 5, 2)))
        self.assertEqual(play(policy, "args-default"), ("service=api minutes=5 limit=2",))
        policy.arguments.assert_called_once_with(BASE)
        self.assertIsNot(policy.arguments.call_args.args[0], BASE)

    def test_rejected_arguments(self):
        for case in ("args-extra", "args-bool"):
            policy = Policies(arguments=Mock(side_effect=ValueError))
            self.assertEqual(play(policy, case), ("arguments=rejected",))
        with self.assertRaisesRegex(ValueError, "Query"):
            play(Policies(arguments=Mock(return_value=BASE)), "args-default")
