import unittest
from unittest.mock import Mock

from .disk_alarm import Alarm, SAFE, SOON, STEADY, Wake
from .patrol import A, B, GENERATIONS, QUEUE, RECOVERING, Step, play
from .runtime import Policies


class PatrolTests(unittest.TestCase):
    def test_expiry_can_wake_sampler_immediately_but_not_spin(self):
        def script(wake, cached, sampled, sample, assess, fail):
            if wake.action == "review":
                return Step(Alarm(), 0, Wake(18, "sample"), "none")
            self.assertEqual(sample(), SAFE)
            return Step(Alarm(False, 0, 18), 0, Wake(24, "sample"), "none")

        policy = Policies(due_timers=Mock(side_effect=lambda q, g, t: (q[1],)), patrol_step=script)
        lines = play(policy, "patrol-late")
        self.assertIn("t=18 review reads=0", lines[0])
        self.assertIn("t=18 sample reads=1", lines[1])
        policy.patrol_step = Mock(return_value=Step(Alarm(), 0, Wake(18, "review"), "none"))
        with self.assertRaisesRegex(ValueError, "推进"):
            play(policy, "patrol-late")

    def test_demo_shows_failed_read_and_two_successes(self):
        lines = play(Policies(), "patrol-demo")
        self.assertIn("unavailable", lines[1])
        self.assertIn(str(SAFE), lines[3])

    def test_review_then_sample_uses_two_generations(self):
        def script(wake, cached, sampled, sample, assess, fail):
            self.assertEqual((cached, sampled), (STEADY, 12))
            return assess(STEADY, 12) if wake.minute == 14 else assess(sample(), 16)

        policy = Policies(due_timers=Mock(side_effect=lambda q, g, t: (q[1],)),
                          disk_risk=Mock(side_effect=["watch", "urgent"]), patrol_step=script,
                          advance_alarm=Mock(side_effect=[(Alarm(False, 0, 12), "none"),
                                                          (Alarm(True, 0, 16), "open")]),
                          next_review=Mock(side_effect=[Wake(16, "sample"), Wake(18, "sample")]))
        lines = play(policy, "patrol-open")
        self.assertIn("review reads=0", lines[0])
        self.assertIn("sample reads=1 event=open", lines[1])
        self.assertEqual(policy.disk_risk.call_args.args[:3], (SOON, 16, 16))
        self.assertEqual(policy.due_timers.call_args.args[1], {"a": 5})

    def test_failed_reads_preserve_last_sample(self):
        def script(wake, cached, sampled, sample, assess, fail):
            self.assertEqual(sampled, 12)
            self.assertIsNone(sample())
            return fail()

        steps = [Step(Alarm(True, 0, 12), i, Wake(t, "sample"), "none")
                 for i, t in enumerate((16, 18, 22, 30), 1)]
        policy = Policies(due_timers=Mock(side_effect=lambda q, g, t: (q[1],)),
                          missed_sample=Mock(side_effect=steps), patrol_step=script)
        self.assertIn("next=sample@30", play(policy, "patrol-down")[-1])
        self.assertEqual(policy.missed_sample.call_args.args[1:], (3, 22))

    def test_failure_does_not_move_sample_timestamp(self):
        hook = Mock(return_value=Step(Alarm(True, 0, 12), 1, Wake(16, "sample"), "none"))
        lines = play(Policies(missed_sample=hook), "miss-first")
        hook.assert_called_once_with(RECOVERING, 0, 15)
        self.assertIn("last=12 failures=1 next=sample@16", lines[0])

    def test_degraded_is_visible_separately(self):
        hook = Mock(return_value=Step(Alarm(True, 0, 12), 3, Wake(19, "sample"), "degraded"))
        self.assertIn("event=degraded active=True", play(Policies(missed_sample=hook), "miss-third")[0])

    def test_demo_preserves_duplicate_callbacks(self):
        self.assertEqual(play(Policies(), "timer-demo").count(str(A)), 2)

    def test_dispatch_receives_snapshot(self):
        hook = Mock(return_value=(B, A))
        self.assertEqual(play(Policies(due_timers=hook), "timer-pair"), ("b/2 sample@13", "a/4 review@14"))
        hook.assert_called_once_with(QUEUE, GENERATIONS, 14)
        self.assertIsNot(hook.call_args.args[1], GENERATIONS)

    def test_idle(self):
        self.assertEqual(play(Policies(due_timers=Mock(return_value=())), "timer-early"), ("idle",))
