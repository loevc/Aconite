from unittest import TestCase
from unittest.mock import Mock

from .recheck import KNOWN, PATHS, TOOLS, play
from .runtime import Policies


class RecheckTests(TestCase):
    def test_failed_binding_changes_available_evidence_and_balance(self):
        def scripted(known, tools, budget, propose, invoke):
            self.assertEqual(propose(known, tools, budget), ("bind",))
            self.assertEqual(invoke("bind"), frozenset())
            self.assertEqual(propose(known, tools[1:], 3), ("disk",))
            observed = invoke("disk")
            self.assertEqual(propose(known | observed, tools[2:], 0), ())
            return known | observed

        policy = Policies(recheck_loop=scripted, cover_path=Mock(side_effect=[("bind",), ("disk",), ()]),
                          residual_needs=Mock(side_effect=[(frozenset({"host-match"}),),
                                                           (frozenset({"disk-4"}),), (frozenset(),)]))
        lines = play(policy, "recheck-switch")
        self.assertEqual(lines[:2], ("bind received=- balance=3", "disk received=disk-4 balance=0"))
        self.assertEqual(policy.residual_needs.call_args_list[1].args[2], frozenset({"host-match"}))
        self.assertIn("disk-4, logs-1", lines[-1])
        self.assertNotIn("disk-2", lines[-1])

    def test_no_invented_evidence_or_unplanned_invocation(self):
        for loop in (lambda f, t, b, p, i: f | {"disk-4"}, lambda f, t, b, p, i: i("disk"),
                     lambda f, t, b, p, i: f):
            with self.assertRaises(ValueError):
                play(Policies(recheck_loop=loop), "recheck-short")

    def test_partial_snapshot_never_contributes_disk_reading(self):
        def scripted(known, tools, budget, propose, invoke):
            self.assertEqual(propose(known, tools, budget), ("snapshot",))
            current = known | invoke("snapshot")
            self.assertEqual(current, KNOWN)
            self.assertEqual(propose(current, tools[:-1], 1), ("bind",))
            current |= invoke("bind")
            self.assertEqual(propose(current, tools[1:3], 0), ())
            return current

        policy = Policies(recheck_loop=scripted, cover_path=Mock(side_effect=[("snapshot",), ("bind",), ()]),
                          residual_needs=Mock(side_effect=[(PATHS[0],), (frozenset({"host-match"}),),
                                                           (frozenset(),)]))
        lines = play(policy, "recheck-partial")
        self.assertIn("host-match, logs-1, probe-3", lines[-1])
        self.assertNotIn("disk-4", str(lines))

    def test_snapshot_alternative_and_budget(self):
        groups = (frozenset({"logs-1", "host-match"}), frozenset({"logs-1", "disk-4"}))
        policy = Policies(residual_needs=Mock(return_value=groups),
                          cover_path=Mock(side_effect=[("snapshot",), None]))
        self.assertEqual(play(policy, "cover-snapshot"), ("plan=snapshot",))
        policy.cover_path.assert_called_with(groups, TOOLS, 3)
        self.assertEqual(play(policy, "cover-tight"), ("unaffordable",))
        policy.cover_path.assert_called_with(groups, TOOLS, 2)

    def test_no_partial_or_duplicate_plan(self):
        for bad in (("bind",), ("logs", "logs"), ("snapshot",), ("absent",)):
            policy = Policies(residual_needs=Mock(return_value=(frozenset({"logs-1", "host-match"}),)),
                              cover_path=Mock(return_value=bad))
            with self.assertRaises(ValueError):
                play(policy, "cover-tight")

    def test_retired_observation_not_a_future_candidate(self):
        self.assertIn("已撤回", play(Policies(), "needs-demo")[0])
        self.assertNotIn("disk-2", KNOWN.union(*PATHS))
        hook = Mock(return_value=(frozenset({"disk-4"}),))
        self.assertEqual(play(Policies(residual_needs=hook), "needs-only"), ("disk-4",))
        hook.assert_called_once_with(PATHS, KNOWN, frozenset({"host-match"}))

    def test_empty_path_and_empty_collection_are_distinct(self):
        policy = Policies(residual_needs=Mock(side_effect=[(frozenset(),), (), (KNOWN,)]))
        self.assertEqual(play(policy, "needs-met"), ("supported",))
        self.assertEqual(play(policy, "needs-none"), ("unreachable",))
        with self.assertRaises(ValueError):
            play(policy, "needs-both")
