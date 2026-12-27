from unittest import TestCase
from unittest.mock import Mock

from .grouped import GROUPS, play
from .runtime import Policies


class GroupedTests(TestCase):
    def test_shared_sql_read_preserves_each_window(self):
        policy = Policies(coalesce=Mock(return_value=((0, 1, 2),)),
                          distribute=Mock(return_value={"new": (6, 7), "old": (2,), "last": (7,)}))
        self.assertEqual(play(policy, "share-range"),
                         ("reads=1", "new=(6, 7)", "old=(2,)", "last=(7,)"))
        self.assertEqual(tuple(r.seq for r in policy.distribute.call_args.args[1]), (6, 7, 5, 3, 2))

    def test_different_watermarks_require_different_reads(self):
        policy = Policies(coalesce=Mock(return_value=((0,), (1,))),
                          distribute=Mock(side_effect=[{"last": (7,)}, {"early": (5,)}]))
        self.assertEqual(play(policy, "share-snapshot"), ("reads=2", "last=(7,)", "early=(5,)"))
        self.assertEqual(tuple(r.seq for r in policy.distribute.call_args.args[1]), (5, 3))

    def test_reject_wrong_recipient(self):
        for ids in ((7,), (2, 2), (4,), (True,)):
            policy = Policies(coalesce=Mock(return_value=((0, 1, 2),)),
                              distribute=Mock(return_value={"new": (6,), "old": ids, "last": ()}))
            with self.assertRaises(ValueError):
                play(policy, "share-range")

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
