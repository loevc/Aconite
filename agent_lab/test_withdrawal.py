from unittest import TestCase
from unittest.mock import Mock, patch

from .runtime import Policies
from .scheduler import JOBS
from .withdrawal import PLAN, REPLAYS, STOPS, Cost, Delivery, Stop, play


class WithdrawalTests(TestCase):
    def test_snapshot_cost_conservation(self):
        hook = Mock(side_effect=[Cost(4, 2, 4), Cost(0, 1, 1), Cost(-1, 5, 6)])
        policy = Policies(reconcile_cost=hook)
        self.assertEqual(play(policy, "cost-snapshot"), ("saved=4 discarded=2 published=4",))
        hook.assert_called_once_with(PLAN, ("a1", "b2"), ("a1",))
        for _ in range(2):
            with self.assertRaises(ValueError):
                play(policy, "cost-snapshot")

    def test_cost_uses_replayed_keys(self):
        policy = Policies(reconcile_cost=Mock(return_value=Cost(6, 4, 0)))
        with patch("agent_lab.withdrawal.replay", return_value=(("a1",), {})) as replay:
            play(policy, "cost-withdrawn")
            replay.assert_called_once_with(policy, PLAN, REPLAYS["write-stop"])
            policy.reconcile_cost.assert_called_once_with(PLAN, ("a1",), ())

    def test_omitted_attempt_cannot_look_like_savings(self):
        policy = Policies(prune_queue=Mock(return_value=()), replay_writes=Mock(return_value=()),
                          reconcile_cost=Mock())
        with self.assertRaisesRegex(ValueError, "遗漏"):
            play(policy, "cost-withdrawn")
        policy.reconcile_cost.assert_not_called()

    def test_replay_separates_call_order_and_context_order(self):
        def scripted(plan, cancelled, invoke):
            first, second, third, last = plan
            self.assertIsNone(invoke(first))
            self.assertEqual(invoke(second).tool, "disk")
            self.assertTrue(cancelled(third))
            self.assertIsNone(invoke(last))
            return ("b2",)

        policy = Policies(prune_queue=Mock(side_effect=[(), (), ("a2",), ()]),
                          publish_result=Mock(side_effect=[False, True, False]), replay_writes=scripted)
        self.assertEqual(play(policy, "write-stop"), ("calls=a1,b2,b3", "b2 disk=100%"))
        self.assertEqual(policy.publish_result.call_count, 3)

    def test_cannot_publish_fabricated_key_or_invoke_cancelled_item(self):
        for hook in (lambda p, c, i: ("a2",), lambda p, c, i: i(p[2])):
            policy = Policies(prune_queue=lambda jobs, stops, now: (jobs[0].key,), replay_writes=hook,
                              publish_result=Mock())
            with self.assertRaises(ValueError):
                play(policy, "write-stop")
            policy.publish_result.assert_not_called()

    def test_decision_controls_visibility(self):
        hook = Mock(side_effect=[False, False, False, True])
        for case, at in (("write-during", 2), ("write-gap", 5), ("write-tie", 6), ("write-after", 7)):
            lines = play(Policies(publish_result=hook), case)
            self.assertEqual(lines[-1], "status=stopped" if at == 7 else "discarded")
            hook.assert_called_with(Delivery(JOBS[0], 0, 6), (Stop("B", 1), Stop("A", at)))

    def test_truthy_non_boolean_cannot_publish(self):
        with self.assertRaises(ValueError):
            play(Policies(publish_result=Mock(return_value="false")), "write-gap")

    def test_snapshot_does_not_mutate_registration(self):
        hook = Mock(side_effect=[(), ("a1", "a2", "a3"), tuple(j.key for j in JOBS)])
        policy = Policies(prune_queue=hook)
        for case, now, expected in (("stop-before", 1, ""), ("stop-arrival", 2, "a1,a2,a3"),
                                    ("stop-deadline", 4, "a1,a2,b1,b2,a3,b3")):
            self.assertEqual(play(policy, case), (f"now={now}", "cancelled=" + expected))
            hook.assert_called_with(JOBS, STOPS, now)

    def test_bad_cancel_keys(self):
        for keys in (["a1"], ("a1", "a1"), ("other",), ([],)):
            with self.assertRaises(ValueError):
                play(Policies(prune_queue=Mock(return_value=keys)), "stop-arrival")
