from unittest import TestCase
from unittest.mock import Mock

from .logtool import BASE, GRANT, Query, Scope, play
from .runtime import Policies


class LogToolTests(TestCase):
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
