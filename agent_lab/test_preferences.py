import unittest
from unittest.mock import Mock

from .preferences import CONTEXTS, DEFAULTS, RULES, Choice, play
from .runtime import Policies


class PreferenceTests(unittest.TestCase):
    def test_turn_and_origin_are_visible(self):
        hook = Mock(return_value={"style": Choice("短段落", "turn"), "language": Choice("中文", "turn")})
        self.assertEqual(play(Policies(resolve_preferences=hook), "pref-once"),
                         ("language=中文 (turn)", "style=短段落 (turn)"))
        hook.assert_called_once_with(CONTEXTS["pref-once"], DEFAULTS, RULES)
        self.assertIsNot(hook.call_args.args[1], DEFAULTS)

    def test_other_tenant_and_expired_turn_do_not_supply_values(self):
        for case in ("pref-neighbor", "pref-next", "pref-elsewhere"):
            hook = Mock(return_value={"language": Choice("中文", "default"), "style": Choice("短段落", "turn")})
            with self.assertRaisesRegex(ValueError, "范围外"):
                play(Policies(resolve_preferences=hook), case)

    def test_demo_needs_no_policy(self):
        self.assertIn("第 4 轮", play(Policies(), "pref-demo")[-1])
