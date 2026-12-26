"""验证目录、选择策略与执行器之间的数据传递。"""

import unittest
from unittest.mock import Mock

from .catalog import CASES, REGISTRY, discover, play
from .runtime import Policies


class CatalogTest(unittest.TestCase):
    def test_scope_is_applied_before_ranking(self):
        pack = Mock(return_value=("logs",))
        selected = discover(Policies(pack=pack), ("db",), 3)
        pack.assert_called_once_with((REGISTRY[0], REGISTRY[2]), 3)
        self.assertEqual(selected, (REGISTRY[2],))

    def test_bad_choices_do_not_reach_prompt(self):
        for names in (("restart",), ("disk",), ("logs", "logs"), ("logs", "status"),
                      ("status", "logs"), ["logs"]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                discover(Policies(pack=Mock(return_value=names)), ("db",), 3)

    def test_display_recomputes_cost_from_registry(self):
        policy = Policies(pack=Mock(return_value=("status", "logs")))
        self.assertEqual(play(policy, CASES["catalog"])[1], "描述开销 6/6，总分 11")
