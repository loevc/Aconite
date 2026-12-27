from unittest import TestCase
from unittest.mock import Mock

from .recheck import KNOWN, PATHS, play
from .runtime import Policies


class RecheckTests(TestCase):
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
