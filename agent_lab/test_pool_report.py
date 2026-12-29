import unittest
from unittest.mock import Mock

from .pool_trace import (ActivitySlice, HolderTime, PoolIncident, PoolSlice, PoolTiming,
                         WaitCitation, WaitCoverage, WaitEvidence, WaitInvestigation, play)
from .runtime import Policies


class PoolReportTests(unittest.TestCase):
    def test_revoked_proof_is_not_reused(self):
        stale = WaitCitation("met", ("A",), 5, 9)
        with self.assertRaisesRegex(ValueError, "仅凭 B"):
            play(Policies(release_pool_report=Mock(return_value=stale)), "pool-report-revoke")

    def test_diagnosis_and_recheck_share_the_same_ranking(self):
        rows = (HolderTime("A", 6, 0, 6), HolderTime("B", 6, 2, 4))
        bounds = WaitCoverage("met", 10, 7, 7)
        proof = WaitCitation("met", ("A",), 5, 9)
        cite = Mock(side_effect=[proof, WaitCitation("unknown", (), 0, 10)])
        assess = Mock()

        def replay(holders, known, target, costs, budget, evaluate, fetch):
            self.assertEqual((holders, known, target), (rows, (), 5000))
            self.assertIs(evaluate, assess)
            self.assertEqual((costs, budget), ({"A": 3, "B": 1}, 4))
            reports = (("B", fetch("B")), ("A", fetch("A")))
            return WaitInvestigation(bounds, 4, ("B", "A"), (), reports)

        def release(holders, result, target, allowed, select):
            self.assertIs(select, cite)
            visible = result.reports if "A" in allowed else result.reports[:1]
            selected = select(holders, visible, target)
            return selected if "A" in allowed else None

        policy = Policies(
            measure_checkout=Mock(side_effect=[PoolTiming(0, 6, 0, 6), PoolTiming(0, 6, 2, 4),
                                               PoolTiming(6, 0, 0, 0)]),
            pool_timeline=Mock(return_value=(PoolSlice(0, 6, 2, 1),)),
            pool_incidents=Mock(return_value=(PoolIncident(0, 6, 4, 6, 1, 6),)),
            rank_pool_holders=Mock(return_value=rows),
            trace_holder_activity=Mock(side_effect=[
                (ActivitySlice(0, 2, ("y",)), ActivitySlice(2, 4, ())),
                (ActivitySlice(0, 5, ("x",)), ActivitySlice(5, 6, ())) ]),
            verify_holder_waits=Mock(side_effect=[WaitEvidence(2, 0, 2, 0), WaitEvidence(5, 0, 1, 0)]),
            investigate_waits=replay, bound_wait_coverage=assess, cite_wait_verdict=cite,
            release_pool_report=release)
        self.assertIn("暂停交付", play(policy, "pool-report-flow")[-1])
        self.assertEqual([c.args[0] for c in policy.verify_holder_waits.call_args_list], ["B", "A"])
        first, last = cite.call_args_list
        self.assertEqual(first.args[0], last.args[0])
        self.assertEqual(last.args[1], (("B", WaitEvidence(2, 0, 2, 0)),))
