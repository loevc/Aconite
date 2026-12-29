import unittest
from unittest.mock import Mock

from .runtime import Policies
from .subscription_queue import rebase_scene


class SubscriptionQueueTests(unittest.TestCase):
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
