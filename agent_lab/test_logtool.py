from unittest import TestCase
from unittest.mock import Mock

from .logtool import BASE, Query, play
from .runtime import Policies


class LogToolTests(TestCase):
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
