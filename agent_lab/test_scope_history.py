import unittest
from unittest.mock import Mock

from .runtime import Policies
from .scope_history import FULL, LIMITED, LOG, NOTES, OPTIONS, STATUS, play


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
