import unittest
from unittest.mock import Mock

from .runtime import Policies
from .subscription_queue import SweepResult, rebase_scene, redeliver_scene, step_scene, sweep_scene


class SubscriptionQueueTests(unittest.TestCase):
    def test_lost_receipt_is_deduplicated_and_reopen_invalidates_retry(self):
        def step(pending, current, limit, plan, poll):
            self.assertEqual(poll(tuple(w.sub for w in pending[:3])),
                             ((0, "reset"), (1, "changed"), (2, "stale")))
            return SweepResult(pending[3:], (("B", "reset"), ("A", "changed"), ("C", "stale")), False)

        def replay(batch, current, send):
            if len(batch) == 3:
                a, b, c = sorted(batch, key=lambda n: n.window.token)
                for item in batch:
                    if item == b:
                        with self.assertRaises(TimeoutError):
                            send(b)
                    else:
                        self.assertEqual(send(item), item == a)
                return b, c
            b, c = batch
            if current[1].sub.epoch == 3:
                self.assertTrue(send(b))
            self.assertTrue(send(c))
            return ()

        policy = Policies(sweep_step=step, deliver_notices=replay)
        for case, count in (("partial", 5), ("reopen", 4), ("flow", 5)):
            with self.subTest(case=case):
                lines = redeliver_scene(policy, "trace-redeliver-" + case)
                self.assertIn(f"{count} 次，实际唤醒 3 次", lines[-1])

    def test_dropping_unconfirmed_notices_fails(self):
        with self.assertRaisesRegex(ValueError, "未确认"):
            redeliver_scene(Policies(deliver_notices=Mock(return_value=())), "trace-redeliver-partial")

    def test_step_retries_with_fresh_snapshot(self):
        def replay(pending, current, limit, plan, poll):
            self.assertEqual(limit, 2)
            if pending is None:
                with self.assertRaises(TimeoutError):
                    poll((current[0].sub, current[1].sub))
                return SweepResult(current, (), True)
            self.assertEqual([w.token for w in pending], list("ABC"))
            x, c, b, a = current
            self.assertEqual((x.token, b.sub.epoch, a.sub.seen), ("X", 4, 2))
            self.assertEqual(poll((a.sub, c.sub)), ((1, "changed"),))
            return SweepResult((), ((next(tokens), "changed"),), False)

        tokens = iter(("B", "C"))
        policy = Policies(sweep_step=replay, plan_sweep=Mock())
        with self.assertRaisesRegex(ValueError, "事件归属"):
            step_scene(policy, "trace-step-flow")
        self.assertEqual(len(step_scene(policy, "trace-step-flow")), 2)

    def test_step_quiet_result_cannot_replace_timeout(self):
        def assume_success(pending, current, limit, plan, poll):
            indices, rest = plan(pending, current, limit)
            try:
                poll(tuple(current[i].sub for i in indices))
            except TimeoutError:
                pass
            return SweepResult(rest, (), False)

        policy = Policies(sweep_step=assume_success)
        self.assertTrue(step_scene(policy, "trace-step-quiet"))
        with self.assertRaisesRegex(ValueError, "完整名单"):
            step_scene(policy, "trace-step-timeout")

    def test_sweep_defers_newcomers_and_refreshes_progress(self):
        def replay(pending, current, limit):
            if current[0].token == "A":
                return (0,), current[1:]
            _, d, b, c = current
            if pending is None:
                return (0, 1), (b, c)
            if not pending:
                return (), ()
            if limit == 1:
                self.assertNotEqual(pending[0].sub.epoch, b.sub.epoch)
                return (3,), (d,)
            self.assertEqual(pending[0].sub.seen, 2)
            return (1,), ()

        self.assertTrue(sweep_scene(Policies(plan_sweep=replay), "trace-sweep-churn"))
        def wrong(pending, current, limit):
            return (0, 1), current[2:]

        with self.assertRaisesRegex(ValueError, "剩余顺序"):
            sweep_scene(Policies(plan_sweep=wrong), "trace-sweep-fair")

    def test_sweep_replays_starvation_with_same_capacity(self):
        starts = []

        def rebase(old, cursor, new):
            self.assertEqual(old[cursor], new[0])
            starts.append(new[0].token)
            return 0

        def rotate(batch, cursor, budget, poll):
            self.assertEqual((cursor, budget), (0, 1))
            return 32, poll(batch[:32])

        def plan(pending, current, limit):
            self.assertEqual(limit, 32)
            if pending is None:
                return tuple(range(32)), current[32:]
            self.assertEqual(pending, (current[0], current[33]))
            return (0, 33), ()

        policy = Policies(rotate_subscriptions=rotate, rebase_cursor=rebase, plan_sweep=plan)
        self.assertIn("窗口 33", sweep_scene(policy, "trace-sweep-flow")[-1])
        self.assertEqual(starts, ["32", "31", "32", "31"])

    def test_old_index_and_reused_token_are_rejected(self):
        for case, wrong, correct in (("trace-rebase-reorder", 2, 1), ("trace-rebase-reopen", 0, 2)):
            with self.subTest(case=case):
                policy = Policies(rebase_cursor=Mock(side_effect=[wrong, correct]))
                with self.assertRaisesRegex(ValueError, "新队列"):
                    rebase_scene(policy, case)
                self.assertTrue(rebase_scene(policy, case))

    def test_second_poll_uses_new_snapshot(self):
        def locate(before, cursor, after):
            self.assertEqual(cursor, 32)
            self.assertEqual(before[34], after[1])
            self.assertNotIn(before[32], after)
            self.assertEqual(after[-1].token, "33")
            self.assertNotEqual(before[33].sub.epoch, after[-1].sub.epoch)
            return 1

        def replay(items, start, budget, poll):
            self.assertEqual(budget, 1)
            if start == 0:
                self.assertEqual(poll(items[:32]), ())
                return 32, ()
            self.assertEqual(start, 1)
            self.assertEqual(poll(items[1:33]), ((0, "changed"),))
            return 33, ((next(indices), "changed"),)

        indices = iter((34, 1))
        policy = Policies(rotate_subscriptions=replay, rebase_cursor=locate)
        with self.assertRaisesRegex(ValueError, "新快照"):
            rebase_scene(policy, "trace-rebase-flow")
        self.assertEqual(len(rebase_scene(policy, "trace-rebase-flow")), 2)
