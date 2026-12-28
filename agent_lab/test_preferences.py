import unittest
from unittest.mock import Mock

from .preferences import CONTEXTS, DEFAULTS, EDITS, FORMATS, RULES, UNDO_CURRENT, Choice, Edit, Impact, Undo, play
from .runtime import Policies


class PreferenceTests(unittest.TestCase):
    def test_savepoint_report_uses_committed_receipt(self):
        def record(db, request, plan, apply):
            self.assertTrue(db.in_transaction)
            self.assertTrue(apply())
            db.execute("INSERT INTO receipt VALUES (?, ?, 'committed')", (request, plan))

        report = Mock(return_value="confirmed")
        policy = Policies(record_undo=record, undo_outcome=report)
        self.assertIn("成功", play(policy, "pref-savepoint-lost")[0])
        self.assertEqual(report.call_args.args[2][0].status, "committed")
        self.assertIn("第二行", play(Policies(), "pref-savepoint-demo")[0])

    def test_partial_undo_cannot_be_reported(self):
        def partial(db, request, plan, apply):
            self.assertFalse(apply())
            db.execute("INSERT INTO receipt VALUES (?, ?, 'stale')", (request, plan))

        policy = Policies(record_undo=partial, undo_outcome=Mock())
        with self.assertRaisesRegex(ValueError, "不一致"):
            play(policy, "pref-savepoint-stale")
        policy.undo_outcome.assert_not_called()

    def test_receipts_only_report_history(self):
        self.assertIn("u2", play(Policies(), "pref-receipt-demo")[-1])
        hook = Mock(side_effect=["unknown", "confirmed", "stale", "mismatch", "invalid"])
        policy = Policies(undo_outcome=hook, commit_undo=Mock())
        self.assertIn("尚未确认", play(policy, "pref-receipt-other")[0])
        self.assertEqual(hook.call_args.args[2][0].request, "u2")
        self.assertIn("后续变化", play(policy, "pref-receipt-late")[0])
        self.assertEqual([r.status for r in hook.call_args.args[2]], ["committed", "stale"])
        self.assertIn("重新预览", play(policy, "pref-receipt-stale")[0])
        self.assertIn("暂停", play(policy, "pref-receipt-reused")[0])
        with self.assertRaises(ValueError):
            play(policy, "pref-receipt-lost")
        policy.commit_undo.assert_not_called()

    def test_commit_demo_and_late_aba(self):
        self.assertIn("表格", play(Policies(), "pref-commit-demo")[-1])
        hook = Mock(return_value=False)
        trace = play(Policies(commit_undo=hook), "pref-commit-aba")
        self.assertEqual(trace[0], "版本冲突，整批未写入")
        self.assertTrue(trace[-1].endswith("v3"))
        self.assertEqual(hook.call_args.args[2:], ({"language": 1, "style": 1}, 4))

    def test_repeated_preview_keeps_original_versions(self):
        def script(db, edits, expected, revision):
            if revision == 3:
                self.assertEqual(expected, {"language": 1, "style": 1})
                return False
            db.execute("UPDATE preference SET action='inherit', value=NULL, version=2 WHERE slot='language'")
            db.execute("UPDATE preference SET action='set', value='列表', version=2 WHERE slot='style'")
            db.commit()
            return True

        trace = play(Policies(commit_undo=script), "pref-commit-retry")
        self.assertEqual(trace[:2], ("已提交", "版本冲突，整批未写入"))

    def test_commit_detects_partial_write_and_false_success(self):
        with self.assertRaisesRegex(ValueError, "误报"):
            play(Policies(commit_undo=Mock(return_value=False)), "pref-commit-clean")

        def partial(db, *args):
            db.execute("UPDATE preference SET version=3 WHERE slot='language'")
            db.commit()
            return False

        for hook in (partial, Mock(return_value=True), Mock(return_value=None)):
            with self.assertRaises(ValueError):
                play(Policies(commit_undo=hook), "pref-commit-race")

    def test_version_guard_blocks_entire_batch(self):
        edits = (Edit("language", "inherit"), Edit("style", "set", "列表"))
        applied = {"style": 1, "language": 1}
        current = {"style": 3, "language": 1}
        policy = Policies(preference_undo=Mock(return_value=Undo(edits, ())),
                          preference_versions=Mock(side_effect=[applied, current]),
                          stale_undo_slots=Mock(return_value=("style",)))
        self.assertEqual(play(policy, "pref-guard-aba"), ("整批暂停，版本已变化：style",))
        policy.stale_undo_slots.assert_called_once_with(edits, applied, current)
        self.assertEqual([len(call.args[1]) for call in policy.preference_versions.call_args_list], [2, 4])

    def test_no_pending_writes_skip_version_guard(self):
        policy = Policies(preference_undo=Mock(return_value=Undo((), ("style",))), preference_versions=Mock())
        self.assertEqual(play(policy, "pref-guard-conflict"), ("整批暂停，冲突字段：style",))
        policy.preference_versions.assert_not_called()

    def test_guard_can_only_flag_pending_slots(self):
        policy = Policies(preference_undo=Mock(return_value=Undo((Edit("style", "set", "列表"),), ())),
                          preference_versions=Mock(return_value={"style": 1, "language": 1}),
                          stale_undo_slots=Mock(return_value=()))
        self.assertEqual(play(policy, "pref-guard-restored"), ("拟撤销 style set 列表",))
        policy.stale_undo_slots.return_value = ("language",)
        with self.assertRaisesRegex(ValueError, "越界"):
            play(policy, "pref-guard-restored")

    def test_version_replay_isolates_equal_snapshots(self):
        hook = Mock(return_value={"language": 1, "style": 3})
        policy = Policies(preference_versions=hook)
        self.assertEqual(play(policy, "pref-version-aba"), ("language=中文 最后变更版=1", "style=默认 最后变更版=3"))
        _, history = hook.call_args.args
        self.assertEqual(history[1], history[3])
        self.assertIsNot(history[1], history[3])
        history[1].clear()
        self.assertIn("style=默认 最后变更版=3", play(policy, "pref-version-aba"))
        self.assertIn("第 3 版", play(Policies(), "pref-version-demo")[-1])

    def test_version_preview_rejects_invalid_revisions(self):
        for result in ({}, {"language": 0}, *({"language": 0, "style": v} for v in (-1, True, 2))):
            with self.subTest(result=result), self.assertRaises(ValueError):
                play(Policies(preference_versions=Mock(return_value=result)), "pref-version-base")

    def test_undo_uses_independent_session_snapshots(self):
        hook = Mock(return_value=Undo((Edit("language", "inherit"), Edit("style", "set", "列表")), ()))
        self.assertEqual(play(Policies(preference_undo=hook), "pref-undo-clean"),
                         ("拟撤销 language inherit", "拟撤销 style set 列表"))
        slots, before, applied, current = hook.call_args.args
        self.assertEqual(slots, ("language", "style"))
        self.assertEqual(before, {"style": "列表"})
        self.assertIsNot(applied, current)
        self.assertIsNot(current, UNDO_CURRENT["pref-undo-clean"])
        self.assertIsNot(applied, UNDO_CURRENT["pref-undo-clean"])

    def test_undo_preview_outcomes(self):
        self.assertIn("表格", play(Policies(), "pref-undo-demo")[-1])
        hook = Mock(side_effect=[Undo((), ("style",)), Undo((), ())])
        policy = Policies(preference_undo=hook)
        self.assertEqual(play(policy, "pref-undo-conflict"), ("整批暂停，冲突字段：style",))
        self.assertEqual(play(policy, "pref-undo-repeat"), ("无需撤销",))

    def test_undo_rejects_invalid_plans(self):
        edit = Edit("language", "inherit")
        for plan in (None, Undo((edit,), ("style",)), Undo((edit, edit), ()), Undo((), ("owner",)),
                     Undo((Edit("style", "set", "英文"),), ()), Undo((Edit("style", "reset", "列表"),), ())):
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                play(Policies(preference_undo=Mock(return_value=plan)), "pref-undo-conflict")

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
