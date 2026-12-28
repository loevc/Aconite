import unittest
from unittest.mock import Mock

from .preferences import CONTEXTS, DEFAULTS, EDITS, FORMATS, RULES, Choice, Impact, play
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
        self.assertIn("取消会话格式", play(Policies(), "pref-impact-demo")[-1])

    def test_preview_keeps_time_and_edits_independent(self):
        updated = RULES[:2] + RULES[3:]
        now = {"style": Choice("短段落", "turn"), "language": Choice("中文", "turn")}
        later = {"style": Choice("列表", "session"), "language": Choice("英文", "memory")}
        revised = {**later, "style": Choice("表格", "memory")}
        resolve = Mock(side_effect=[now, now, later, revised])
        impact = Mock(return_value=(Impact("style", "same", "value"),))
        policy = Policies(edit_session_rules=Mock(return_value=updated), resolve_preferences=resolve,
                          preference_impact=impact)
        self.assertEqual(play(policy, "pref-impact-later"), ("style 本轮无变化，下轮值变化",))
        impact.assert_called_once_with(("style",), now, now, later, revised)
        self.assertEqual([(c.args[0].turn, c.args[2]) for c in resolve.call_args_list],
                         [(3, RULES), (3, updated), (4, RULES), (4, updated)])
        policy.edit_session_rules.assert_called_once()

    def test_preview_rejects_unrequested_field(self):
        choices = {"style": Choice("列表", "session"), "language": Choice("英文", "memory")}
        policy = Policies(edit_session_rules=Mock(return_value=RULES), resolve_preferences=Mock(return_value=choices),
                          preference_impact=Mock(return_value=(Impact("language", "same", "same"),)))
        with self.assertRaisesRegex(ValueError, "编辑顺序"):
            play(policy, "pref-impact-same")

    def test_session_edit_feeds_resolution_without_mutating_source(self):
        updated = RULES[:2] + RULES[3:]
        edit = Mock(return_value=updated)
        resolve = Mock(return_value={"style": Choice("表格", "memory"), "language": Choice("英文", "memory")})
        policy = Policies(edit_session_rules=edit, resolve_preferences=resolve)
        self.assertEqual(play(policy, "pref-inherit")[-1], "style=表格 (memory)")
        edit.assert_called_once_with(CONTEXTS["pref-next"], RULES, FORMATS, EDITS["pref-inherit"][1])
        resolve.assert_called_once_with(CONTEXTS["pref-next"], DEFAULTS, updated)
        self.assertEqual(RULES[2].value, "列表")

    def test_wrong_scope_never_reaches_resolver(self):
        for bad in (RULES[1:], RULES[:-1], RULES + (RULES[2],)):
            policy = Policies(edit_session_rules=Mock(return_value=bad), resolve_preferences=Mock())
            with self.assertRaises(ValueError):
                play(policy, "pref-shadow")
            policy.resolve_preferences.assert_not_called()

    def test_invalid_batch_does_not_apply_first_edit(self):
        policy = Policies(edit_session_rules=Mock(side_effect=ValueError("invalid")), resolve_preferences=Mock())
        with self.assertRaisesRegex(ValueError, "invalid"):
            play(policy, "pref-invalid")
        policy.resolve_preferences.assert_not_called()
