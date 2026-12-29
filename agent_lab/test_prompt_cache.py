import unittest
from unittest.mock import Mock

from .prompt_cache import (PROMPT, SCOPE, PrefixHit, PrefillBudget, PrefillPlan,
                           pin_scene, prefill_scene, prefix_scene)
from .runtime import Policies


class PrefixSceneTests(unittest.TestCase):
    def test_pin_flow_reprices_shorter_hit(self):
        def replay(scope, tokens, hint, limits, pin, budget, generate):
            with pin(scope, tokens, hint) as actual:
                self.assertEqual(actual, PrefixHit("system", 4))
                plan = budget(12, actual, limits)
                self.assertEqual(generate(tokens, actual, plan), "模拟回答")
            return "admit", "模拟回答"

        select = Mock(side_effect=[PrefixHit("tools", 8), PrefixHit("system", 4)])
        budget = Mock(return_value=PrefillPlan("admit", 8, 3, 43))
        policy = Policies(select_prefix=select, budget_prefill=budget, launch_prefill=replay)
        self.assertIn("43", pin_scene(policy, "trace-pin-flow")[0])
        self.assertEqual([item.args[3] for item in select.call_args_list], [19, 20])
        budget.assert_called_once_with(12, PrefixHit("system", 4), PrefillBudget(16, 3, 6, 43))

    def test_pin_guards_revoke_and_eviction(self):
        def revoked(scope, tokens, hint, limits, pin, budget, generate):
            with pin(scope, tokens, hint) as actual:
                self.assertIsNone(actual)
            return "revoked", None

        def evicted(scope, tokens, hint, limits, pin, budget, generate):
            with pin(scope, tokens, hint) as actual:
                self.assertEqual(actual, PrefixHit(None, 0))
                self.assertEqual(budget(len(tokens), actual, limits).decision, "budget")
            return "budget", None

        self.assertTrue(pin_scene(Policies(launch_prefill=revoked), "trace-pin-revoke"))
        self.assertTrue(pin_scene(Policies(launch_prefill=evicted), "trace-pin-evict"))

    def test_pin_cannot_release_before_generation(self):
        def timely(scope, tokens, hint, limits, pin, budget, generate):
            with pin(scope, tokens, hint) as actual:
                generate(tokens, actual, budget(len(tokens), actual, limits))

        self.assertIn("原异常", pin_scene(Policies(launch_prefill=timely), "trace-pin-error")[0])

        def early(scope, tokens, hint, limits, pin, budget, generate):
            with pin(scope, tokens, hint) as actual:
                plan = budget(len(tokens), actual, limits)
            generate(tokens, actual, plan)

        with self.assertRaises(TimeoutError):
            pin_scene(Policies(launch_prefill=early), "trace-pin-error")

    def test_prefill_limits_are_independent(self):
        budget = Mock(side_effect=[PrefillPlan("admit", 0, 4, 32), PrefillPlan("context", 0, 0, 0),
                                   PrefillPlan("admit", 4, 3, 35), PrefillPlan("budget", 4, 0, 0)])
        policy = Policies(budget_prefill=budget)
        self.assertIn("context", prefill_scene(policy, "trace-prefill-window")[1])
        self.assertIn("budget", prefill_scene(policy, "trace-prefill-points")[1])
        self.assertEqual([(c.args[1].reused, c.args[2].window, c.args[2].points)
                          for c in budget.call_args_list],
                         [(12, 16, 38), (12, 14, 38), (8, 16, 38), (8, 16, 34)])

    def test_prefill_rechecks_cache_when_it_expires(self):
        select = Mock(side_effect=[PrefixHit("tools", 8), PrefixHit(None, 0)])
        budget = Mock(side_effect=[PrefillPlan("admit", 4, 3, 35), PrefillPlan("budget", 12, 0, 0)])
        lines = prefill_scene(Policies(select_prefix=select, budget_prefill=budget), "trace-prefill-flow")
        self.assertIn("预留 35", lines[0])
        self.assertIn("预留 0", lines[1])
        self.assertEqual([c.args[3] for c in select.call_args_list], [19, 20])
        self.assertEqual([c.args[1].reused for c in budget.call_args_list], [8, 0])
        for size, _, limits in (c.args for c in budget.call_args_list):
            self.assertEqual((size, limits), (12, PrefillBudget(16, 3, 6, 38)))
        peer = Mock(return_value=PrefixHit("peer", 12))
        with self.assertRaisesRegex(ValueError, "所属读者"):
            prefill_scene(Policies(select_prefix=peer, budget_prefill=budget), "trace-prefill-flow")
        self.assertEqual(budget.call_count, 2)

    def test_edit_moves_across_blocks(self):
        select = Mock(side_effect=[PrefixHit("full", 4), PrefixHit("full", 8)])
        lines = prefix_scene(Policies(select_prefix=select), "trace-prefix-edit")
        self.assertIn("需计算 8", lines[0])
        self.assertIn("需计算 4", lines[1])
        for invocation, position in zip(select.call_args_list, (5, 10), strict=True):
            scope, tokens, entries, now, block = invocation.args
            self.assertEqual((scope, entries[0].tokens, now, block), (SCOPE, PROMPT, 10, 4))
            self.assertEqual([i for i, t in enumerate(tokens) if t != PROMPT[i]], [position])

    def test_scope_excludes_longer_candidates(self):
        select = Mock(side_effect=[PrefixHit("short", 8), PrefixHit(None, 0)])
        prefix_scene(Policies(select_prefix=select), "trace-prefix-scope")
        peer, old, tuned = select.call_args.args[2]
        self.assertNotEqual(peer.scope.viewer, SCOPE.viewer)
        self.assertNotEqual(old.scope.grant_epoch, SCOPE.grant_epoch)
        self.assertNotEqual(tuned.scope.adapter, SCOPE.adapter)
        with self.assertRaisesRegex(ValueError, "授权范围"):
            prefix_scene(Policies(select_prefix=Mock(return_value=PrefixHit("peer", 12))), "trace-prefix-scope")

    def test_expiration_is_exclusive(self):
        select = Mock(side_effect=[PrefixHit("full", 12), PrefixHit("short", 8), PrefixHit(None, 0)])
        prefix_scene(Policies(select_prefix=select), "trace-prefix-expiry")
        self.assertEqual([item.args[3] for item in select.call_args_list], [19, 20, 30])
        self.assertEqual([entry.expires for entry in select.call_args.args[2]], [20, 30])
