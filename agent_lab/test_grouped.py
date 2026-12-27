from contextlib import closing
from unittest import TestCase
from unittest.mock import Mock

from .grouped import Difference, GROUPS, STREAMS, audit, play, stream
from .logtool import LOGS, database
from .runtime import Policies


class GroupedTests(TestCase):
    def test_reference_comparison_and_faults(self):
        expected = {"new": (6, 7), "old": (2,), "last": (7,)}
        with closing(database(LOGS)) as db:
            for case, changes, candidate in (
                ("compare-equal", (), expected),
                ("compare-order", (Difference("new", 0, 6, 7),), dict(expected, new=(7, 6))),
                ("compare-drop", (Difference("old", 0, 2, None),), dict(expected, old=())),
            ):
                policy = Policies(discrepancies=Mock(return_value=changes))
                self.assertEqual(audit(policy, db, STREAMS[case], expected, case), changes)
                policy.discrepancies.assert_called_once_with(expected, candidate)
            with self.assertRaisesRegex(ValueError, "逐单"):
                audit(Policies(discrepancies=Mock(return_value=())), db, STREAMS["compare-drop"],
                      expected, "compare-drop")

    def test_order_regression_blocks_release(self):
        policy = Policies(coalesce=Mock(return_value=((0, 1, 2),)),
                          distribute=Mock(side_effect=[{"new": (6,), "old": (), "last": ()}]
                                          + [{"new": (6, 7), "old": (), "last": (7,)}] * 3
                                          + [{"new": (6, 7), "old": (2,), "last": (7,)}]),
                          satisfied=Mock(side_effect=[False] * 4 + [True]),
                          discrepancies=Mock(return_value=(Difference("new", 0, 6, 7),)))
        trace = play(policy, "compare-order")
        self.assertEqual(trace[0], "shared_reads=1 reference_reads=3")
        self.assertEqual(trace[-1], "release=hold")

    def test_short_scan_stops_before_next_row(self):
        def source():
            yield LOGS[5]
            yield LOGS[6]
            self.fail("不应请求第三条记录")

        policy = Policies(distribute=Mock(side_effect=[{"new": (6,), "last": ()},
                                                       {"new": (6, 7), "last": (7,)}]),
                          satisfied=Mock(side_effect=[False, True]))
        result, count = stream(policy, STREAMS["rows-short"], source())
        self.assertEqual(count, 2)
        self.assertEqual(result["last"], (7,))
        policy.satisfied.assert_called_with(STREAMS["rows-short"], result, LOGS[6])

    def test_deep_scan_uses_earlier_minutes(self):
        incomplete = {"new": (6, 7), "old": (), "last": (7,)}
        policy = Policies(coalesce=Mock(return_value=((0, 1, 2),)),
                          distribute=Mock(side_effect=[{"new": (6,), "old": (), "last": ()},
                                                       incomplete, incomplete, incomplete,
                                                       dict(incomplete, old=(2,))]),
                          satisfied=Mock(side_effect=[False] * 4 + [True]))
        trace = play(policy, "rows-deep")
        self.assertIn("rows=5", trace)
        self.assertIn("old=(2,)", trace)

    def test_empty_source_has_no_stop_callback(self):
        policy = Policies(satisfied=Mock())
        self.assertEqual(stream(policy, STREAMS["rows-short"], iter(())), ({"new": (), "last": ()}, 0))
        policy.satisfied.assert_not_called()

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
