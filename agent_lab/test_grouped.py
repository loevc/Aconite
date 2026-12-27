from unittest import TestCase
from unittest.mock import Mock

from .grouped import GROUPS, play
from .runtime import Policies


class GroupedTests(TestCase):
    def test_request_mapping(self):
        policy = Policies(coalesce=Mock(return_value=((0, 1, 2),)))
        self.assertEqual(play(policy, "group-overlap"), ("group=new,old,last",))
        policy.coalesce.assert_called_once_with(GROUPS["group-overlap"])

    def test_reject_invalid_batches(self):
        for case, grouping in (("group-separate", ((0, 1), (2,))),
                               ("group-separate", ((0, 2), (1,))),
                               ("group-gap", ((0, 1),)),
                               ("group-overlap", ((0,), (0,), (2,))),
                               ("group-overlap", ((0,), ()))):
            with self.assertRaises(ValueError):
                play(Policies(coalesce=Mock(return_value=grouping)), case)
