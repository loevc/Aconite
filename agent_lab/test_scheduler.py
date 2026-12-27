from unittest import TestCase
from unittest.mock import Mock, patch

from .runtime import Policies
from .scheduler import JOBS, RUNS, Outcome, Totals, play


class SchedulerTests(TestCase):
    def test_report_keeps_expired_ticket(self):
        policy = Policies(queue_stats=Mock(return_value={"B": Totals(0, 0, 1, 3), "A": Totals(1, 0, 0, 0)}))
        self.assertEqual(play(policy, "queue-report"), ("A started=1 failed=0 expired=0 wait_ms=0",
                                                       "B started=0 failed=0 expired=1 wait_ms=3"))
        policy.queue_stats.assert_called_with((Outcome(JOBS[0], 0, True), Outcome(JOBS[2], None, False)))
        policy.queue_stats.return_value = {"A": Totals(1, 0, 0, 0)}
        with self.assertRaises(ValueError):
            play(policy, "queue-report")

    def test_worker_report_uses_live_outcomes(self):
        rows = (Outcome(JOBS[3], 4, False),)
        policy = Policies(queue_stats=Mock(return_value={"B": Totals(1, 1, 0, 2)}))
        with patch("agent_lab.scheduler.simulate", return_value=(("trace",), rows)) as worker:
            self.assertEqual(play(policy, "worker-report"), ("trace", "B started=1 failed=1 expired=0 wait_ms=2"))
            worker.assert_called_once_with(policy, *RUNS["worker-timeout"])
            policy.queue_stats.assert_called_once_with(rows)

    def test_idle_then_execute(self):
        policy = Policies(heads=Mock(side_effect=[(), ("b3",)]), fair=Mock(side_effect=[None, "b3"]),
                          tick=Mock(side_effect=[(5, {}), (7, {"B": 2})]))
        self.assertEqual(play(policy, "worker-idle"), ("0->5 idle", "5->7 b3 ok"))
        policy.tick.assert_called_with(5, {}, JOBS[-1], ())

    def test_timeout_is_charged_and_expiration_skips_dispatch(self):
        policy = Policies(heads=Mock(side_effect=[("a1",), ("a2", "b2"), ("a2", "b3"),
                                                 ("a2",), ("a3",)]),
                          fair=Mock(side_effect=["a1", "b2", "b3", "a2", "a3"]),
                          tick=Mock(side_effect=[(4, {"A": 4}), (6, {"A": 4, "B": 2}),
                                                 (8, {"A": 4, "B": 4}), (10, {"A": 6, "B": 4}),
                                                 (11, {"A": 7, "B": 4})]))
        self.assertEqual(play(policy, "worker-timeout"),
                         ("0->4 a1 ok", "b1 expired", "4->6 b2 timeout", "6->8 b3 ok",
                          "8->10 a2 ok", "10->11 a3 ok"))
        self.assertEqual(policy.fair.call_args_list[2].args[1], {"A": 4, "B": 2})

    def test_clock_must_progress(self):
        for end in (0, 4, 6):
            policy = Policies(heads=Mock(return_value=()), fair=Mock(return_value=None),
                              tick=Mock(return_value=(end, {})))
            with self.assertRaises(ValueError):
                play(policy, "worker-idle")

    def test_weights_change_while_service_stays_fixed(self):
        policy = Policies(heads=Mock(return_value=("a1", "b1")), fair=Mock(side_effect=["b1", "a1", "a1"]))
        for case, weights, key in (("fair-even", {}, "b1"), ("fair-weight", {"A": 3}, "a1"),
                                   ("fair-tie", {"A": 2}, "a1")):
            self.assertEqual(play(policy, case)[-1], "pick=" + key)
            policy.fair.assert_called_with((JOBS[0], JOBS[2]), {"A": 4, "B": 2}, weights)

    def test_pick_must_be_ready(self):
        for key in (None, "a2"):
            with self.assertRaises(ValueError):
                play(Policies(heads=Mock(return_value=("a1",)), fair=Mock(return_value=key)), "fair-even")

    def test_snapshot_times(self):
        policy = Policies(heads=Mock(side_effect=[("a1",), ("a1", "b1"), ("a1", "b2")]))
        for case, now, line in (("queue-start", 0, "heads=a1"), ("queue-wait", 3, "heads=a1,b1"),
                                ("queue-expire", 4, "heads=a1,b2")):
            self.assertEqual(play(policy, case)[-1], line)
            policy.heads.assert_called_with(JOBS, now)

    def test_invalid_head_cannot_run(self):
        for keys in (("a1", "a2"), ("b1",), ("b3",), ("other",)):
            with self.assertRaises(ValueError):
                play(Policies(heads=Mock(return_value=keys)), "queue-expire")
