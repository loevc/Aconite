import unittest
from unittest.mock import Mock

from .memory_forget import HISTORIES, INDEX, LIN, Head, play
from .runtime import Policies


class ForgetTests(unittest.TestCase):
    def test_missing_value_keeps_version_in_trace(self):
        hook = Mock(return_value={"style": Head(2, None)})
        self.assertEqual(play(Policies(memory_heads=hook), "forget-late"), ("style@2 forgotten",))
        hook.assert_called_once_with(LIN, HISTORIES["forget-late"])

    def test_empty_scope_and_demo(self):
        self.assertEqual(play(Policies(memory_heads=Mock(return_value={})), "forget-foreign"), ("empty",))
        self.assertEqual(len(play(Policies(), "forget-demo")), 4)

    def test_retrieval_uses_versions_without_body(self):
        current = {"style": Head(2, None), "language": Head(1, "m2")}
        policy = Policies(memory_heads=Mock(return_value=current), memory_hits=Mock(return_value=("lang",)))
        self.assertEqual(play(policy, "recall-forgotten"), ("selected=lang",))
        policy.memory_heads.assert_called_once_with(LIN, HISTORIES["forget-late"])
        policy.memory_hits.assert_called_once_with(LIN, current, INDEX, 2)
        self.assertIsNot(policy.memory_hits.call_args.args[1], current)

    def test_reject_unknown_duplicate_or_foreign_key(self):
        for keys in (("fake",), ("lang", "lang"), ("external",)):
            policy = Policies(memory_heads=Mock(return_value={}), memory_hits=Mock(return_value=keys))
            with self.assertRaisesRegex(ValueError, "越界"):
                play(policy, "recall-original")
