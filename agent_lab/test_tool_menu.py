import json
from unittest import TestCase
from unittest.mock import Mock

from .runtime import Policies
from .tool_menu import DEFS, GOALS, OFFERS, ROOTS, Score, play


class ToolMenuTests(TestCase):
    def test_selection_measures_combined_json_once(self):
        def scripted(names, budget, floor, inspect):
            self.assertEqual((names, budget, floor), (tuple(ROOTS), 203, 4))
            self.assertEqual(inspect(("disk", "snapshot")), (202, Score(12, 4)))
            return ("disk", "snapshot")

        policy = Policies(schema_refs=Mock(return_value=tuple(sorted(DEFS))),
                          menu_score=Mock(return_value=Score(12, 4)), select_menu=scripted)
        self.assertEqual(play(policy, "menu-steady"), ("tools=disk,snapshot", "bytes=202 normal=12 worst=4"))
        policy.schema_refs.assert_called_once()
        policy.menu_score.assert_called_once()

    def test_selection_checks_both_constraints(self):
        policy = Policies(schema_refs=Mock(return_value=tuple(sorted(DEFS))),
                          menu_score=Mock(return_value=Score(12, 4)),
                          select_menu=Mock(return_value=("disk", "snapshot")))
        for case in ("menu-tight", "menu-redundant"):
            with self.assertRaisesRegex(ValueError, "最低保障"):
                play(policy, case)
        policy.select_menu.return_value = None
        self.assertEqual(play(policy, "menu-tight"), ("no feasible menu",))

    def test_goal_inputs_do_not_change_between_menus(self):
        hook = Mock(side_effect=[Score(12, 0), Score(12, 3), Score(12, 12)])
        policy = Policies(menu_score=hook)
        for case, names, low in (("loss-single", ("snapshot",), 0), ("loss-pair", ("logs", "disk"), 3),
                                 ("loss-backup", ("logs", "disk", "snapshot"), 12)):
            self.assertEqual(play(policy, case), (f"normal=12 worst={low}",))
            hook.assert_called_with({name: OFFERS[name] for name in names}, GOALS)

    def test_invalid_scores_rejected(self):
        for bad in (Score(12, 13), Score(15, 0), Score(2, -1), Score(True, 0)):
            with self.assertRaises(ValueError):
                play(Policies(menu_score=Mock(return_value=bad)), "loss-pair")

    def test_shared_definition_rendering(self):
        hook = Mock(return_value=tuple(sorted(DEFS)))
        text, cost = play(Policies(schema_refs=hook), "schema-pair")
        hook.assert_called_once_with(("window", "volume"), DEFS)
        self.assertEqual(set(json.loads(text)["defs"]), set(DEFS))
        self.assertEqual(text.count("目标主机"), 1)
        self.assertGreater(len(text.encode()), len(text))
        self.assertEqual(cost, f"bytes={len(text.encode())}")

    def test_invalid_catalog_rejected(self):
        self.assertIn("scope -> host", play(Policies(), "schema-demo"))
        for refs in ((), ("scope",), ("host", "scope", "scope"), ("host", "missing", "scope")):
            with self.assertRaises(ValueError):
                play(Policies(schema_refs=Mock(return_value=refs)), "schema-status")
