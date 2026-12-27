import unittest
from unittest.mock import Mock

from .runtime import Policies
from .scope_history import FULL, LIMITED, LOG, NOTES, OPTIONS, REQUEST, STATUS, Inputs, play


class ScopeHistoryTests(unittest.TestCase):
    def test_same_final_scope_different_history(self):
        self.assertEqual(len(play(Policies(), "grant-demo")), 3)
        hook = Mock(return_value={LOG: 3, STATUS: 1})
        self.assertEqual(play(Policies(grant_epochs=hook), "grant-back"),
                         ("api/status since=1", "api/logs since=3"))
        hook.assert_called_once_with(OPTIONS, (FULL, LIMITED, FULL))

    def test_withdrawn_item_cannot_be_displayed(self):
        with self.assertRaisesRegex(ValueError, "范围"):
            play(Policies(grant_epochs=Mock(return_value={LOG: 1})), "grant-narrow")

    def test_lineage_receives_complete_graph_and_current_epochs(self):
        active = {LOG: 3, STATUS: 1}
        hook = Mock(return_value=frozenset(("fresh", "health", "update")))
        policy = Policies(grant_epochs=Mock(return_value=active), usable_notes=hook)
        self.assertEqual(play(policy, "lineage-back"), ("usable=fresh,health,update",))
        hook.assert_called_once_with(NOTES, active, 3)

    def test_fabricated_note_is_rejected(self):
        policy = Policies(grant_epochs=Mock(return_value={}), usable_notes=Mock(return_value=frozenset(["fake"])))
        with self.assertRaisesRegex(ValueError, "未知证据"):
            play(policy, "lineage-cycle")

    def test_only_selected_observations_reach_reply(self):
        hook = Mock(return_value=Inputs(("health",), (LOG,), (), ()))
        valid = frozenset(("health",))
        policy = Policies(grant_epochs=Mock(return_value={LOG: 3, STATUS: 1}),
                          usable_notes=Mock(return_value=valid), reply_inputs=hook)
        self.assertEqual(play(policy, "reply-recollect"), ("复用 health：API 运行中", "补查 logs：API 新采样出现超时"))
        hook.assert_called_once_with(REQUEST, NOTES[:4], valid, FULL, 1)

    def test_reject_stale_or_over_budget_or_duplicate(self):
        for plan in (Inputs(("raw", "health"), (), (), ()), Inputs(("health",), (LOG,), (), ()),
                     Inputs(("health", "health"), (), (), (LOG,)), Inputs((), (), (), (LOG,))):
            policy = Policies(grant_epochs=Mock(return_value={LOG: 3, STATUS: 1}),
                              usable_notes=Mock(return_value=frozenset(("health",))),
                              reply_inputs=Mock(return_value=plan))
            with self.assertRaises(ValueError):
                play(policy, "reply-postpone")

    def test_deny_unauthorized_fetch_with_spare_budget(self):
        policy = Policies(grant_epochs=Mock(return_value={STATUS: 1}),
                          usable_notes=Mock(return_value=frozenset(("health",))),
                          reply_inputs=Mock(return_value=Inputs(("health",), (LOG,), (), ())))
        with self.assertRaisesRegex(ValueError, "授权"):
            play(policy, "reply-restricted")

    def test_display_rechecks_epoch_after_bad_upstream_filter(self):
        policy = Policies(grant_epochs=Mock(return_value={STATUS: 1, LOG: 3}),
                          usable_notes=Mock(return_value=frozenset(("health", "raw"))),
                          reply_inputs=Mock(return_value=Inputs(("raw", "health"), (), (), ())))
        with self.assertRaisesRegex(ValueError, "拒绝复用"):
            play(policy, "reply-recollect")
