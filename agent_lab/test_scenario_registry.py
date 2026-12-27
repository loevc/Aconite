import unittest

from .__main__ import PRACTICE_MODULES, catalog, lesson_numbers, streaming, team


class ScenarioRegistryTests(unittest.TestCase):
    def test_module_scenario_names_are_unique(self):
        owners = {}
        for module in (*PRACTICE_MODULES, catalog, streaming, team):
            for name in module.CASES:
                self.assertNotIn(name, owners, f"{module.__name__} 重复注册了 {name}")
                owners[name] = module.__name__

    def test_distinct_lesson_dependencies(self):
        self.assertEqual(lesson_numbers("approval-expired"), {49, 50, 51})
        self.assertEqual(lesson_numbers("review-expired"), {59, 60, 61, 62, 63})
        self.assertEqual(lesson_numbers("fallback-none"), {65, 68, 69, 70, 71})
        self.assertEqual(lesson_numbers("fallback-unaffordable"), {181, 182})
