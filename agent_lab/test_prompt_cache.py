import unittest
from unittest.mock import Mock

from .prompt_cache import PROMPT, SCOPE, PrefixHit, prefix_scene
from .runtime import Policies


class PrefixSceneTests(unittest.TestCase):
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
