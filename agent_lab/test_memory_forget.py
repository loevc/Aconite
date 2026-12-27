import unittest
from unittest.mock import Mock

from .memory_forget import HISTORIES, LIN, Head, play
from .runtime import Policies


class ForgetTests(unittest.TestCase):
    def test_missing_value_keeps_version_in_trace(self):
        hook = Mock(return_value={"style": Head(2, None)})
        self.assertEqual(play(Policies(memory_heads=hook), "forget-late"), ("style@2 forgotten",))
        hook.assert_called_once_with(LIN, HISTORIES["forget-late"])

    def test_empty_scope_and_demo(self):
        self.assertEqual(play(Policies(memory_heads=Mock(return_value={})), "forget-foreign"), ("empty",))
        self.assertEqual(len(play(Policies(), "forget-demo")), 4)
