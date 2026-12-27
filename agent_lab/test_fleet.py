import unittest
from unittest.mock import Mock

from .disk_alarm import Alarm, SAFE, Wake
from .patrol import Step
from .fleet import B, C, FRESH, PACKETS, PRIMARY, QUEUE, ROUTES, play
from .runtime import Policies


class FleetTests(unittest.TestCase):
    def test_second_tenant_has_its_own_receipt_after_timeout(self):
        def tick(timers, groups, collect, advance):
            with self.assertRaises(TimeoutError):
                collect(groups[0])
            self.assertEqual(collect(groups[1]), {"c": SAFE})
            return advance(B, None), advance(C, SAFE)

        policy = Policies(due_timers=Mock(return_value=(B, C)),
                          collector_batches=Mock(return_value=((B,), (C,))),
                          match_samples=Mock(return_value={"c": SAFE}), fleet_tick=tick,
                          patrol_step=Mock(return_value=Step(Alarm(), 0, Wake(21, "sample"), "none")))
        lines = play(policy, "fleet-timeout")
        self.assertEqual(lines[:2], ("q1 volumes=b", "q2 volumes=c"))
        key, endpoint, group, packets = policy.match_samples.call_args.args
        self.assertEqual((key, endpoint, group), ("q2", ROUTES["c"], (C,)))
        self.assertEqual((packets[0].batch, packets[0].endpoint), ("q2", ROUTES["c"]))

    def test_late_batch_uses_actual_execution_minute(self):
        def tick(timers, groups, collect, advance):
            self.assertEqual(collect(groups[0]), {"b": None, "a": SAFE})
            return (advance(B, None), advance(FRESH, SAFE))

        policy = Policies(due_timers=Mock(return_value=(B, FRESH)),
                          collector_batches=Mock(return_value=((B, FRESH),)),
                          match_samples=Mock(return_value={"b": None, "a": SAFE}),
                          fleet_tick=tick, patrol_step=Mock(side_effect=[
                              Step(Alarm(), 3, Wake(19, "sample"), "degraded"),
                              Step(Alarm(), 0, Wake(21, "sample"), "resolve")]))
        lines = play(policy, "fleet-conflict")
        self.assertIn("b event=degraded", lines[1])
        self.assertIn("a event=resolve", lines[2])
        self.assertEqual(policy.patrol_step.call_args_list[0].args[0], Wake(15, "sample"))

    def test_timeout_does_not_fabricate_packets(self):
        def tick(timers, groups, collect, advance):
            with self.assertRaises(TimeoutError):
                collect(groups[0])
            return (advance(B, None),)

        policy = Policies(due_timers=Mock(return_value=(B,)), collector_batches=Mock(return_value=((B,),)),
                          match_samples=Mock(), fleet_tick=tick,
                          patrol_step=Mock(return_value=Step(Alarm(), 3, Wake(19, "sample"), "degraded")))
        play(policy, "fleet-timeout")
        policy.match_samples.assert_not_called()

    def test_results_keep_failure_position_and_static_forecast(self):
        hook = Mock(return_value={"b": None, "a": SAFE})
        lines = play(Policies(match_samples=hook), "sample-clash")
        hook.assert_called_once_with("q1", PRIMARY, (B, FRESH), PACKETS["sample-clash"])
        self.assertEqual(lines, ("b=failed", f"a={SAFE}"))

    def test_omitted_result_fails_fast(self):
        policy = Policies(match_samples=Mock(return_value={"a": SAFE}))
        with self.assertRaisesRegex(ValueError, "每个卷"):
            play(policy, "sample-partial")

    def test_demo_keeps_original_queue(self):
        lines = play(Policies(), "fleet-demo")
        self.assertEqual(len(lines), len(QUEUE))
        self.assertIn("c/1 sample@13 billing/east", lines)

    def test_coalesced_order_reaches_batcher(self):
        ready = (B, C, FRESH)
        hook = Mock(return_value=((B, FRESH), (C,)))
        policy = Policies(due_timers=Mock(return_value=ready), collector_batches=hook)
        self.assertEqual(play(policy, "fleet-pair"), ("b,a", "c"))
        hook.assert_called_once_with(ready, ROUTES, 2)

    def test_cross_tenant_group_blocked(self):
        policy = Policies(due_timers=Mock(return_value=(B, C)), collector_batches=Mock(return_value=((B, C),)))
        with self.assertRaisesRegex(ValueError, "范围"):
            play(policy, "fleet-pair")

    def test_duplicate_cannot_replace_missing_volume(self):
        policy = Policies(due_timers=Mock(return_value=(B, C)), collector_batches=Mock(return_value=((B, B),)))
        with self.assertRaisesRegex(ValueError, "重复"):
            play(policy, "fleet-pair")
