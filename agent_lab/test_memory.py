"""用固定的策略输出来验证归档与执行器间的边界。"""

import unittest
from unittest.mock import Mock

from .memory import ARCHIVE, recall
from .runtime import Policies


class MemoryTest(unittest.TestCase):
    def test_rehydrate_original_notes(self):
        visible = Mock(return_value=("m1", "m4"))
        result = recall(Policies(visible=visible), "lin", "db")
        visible.assert_called_once_with(ARCHIVE, "lin", "db")
        self.assertEqual(result, (ARCHIVE[0], ARCHIVE[3]))

    def test_reject_bad_selection(self):
        for keys in [("m1", "m2"), ("m3",), ("missing",), ("m1", "m1"), ["m1"], (1,)]:
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                recall(Policies(visible=Mock(return_value=keys)), "lin", "db")

    def test_no_policy_no_access(self):
        with self.assertRaisesRegex(ValueError, "LAB-08"):
            recall(Policies(), "lin", "db")
