import unittest
from unittest.mock import Mock

from .memory_forget import HISTORIES, INDEX, LIN, Head, Selection, Store, play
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

    def test_demo_never_exposes_stale_summary(self):
        self.assertEqual(play(Policies(), "attach-demo"), ("stale 0->1", "attached revision=1", "用中文回答"))

    def test_storage_rejects_stale_keys_even_with_new_revision(self):
        store = Store(1)
        self.assertFalse(store.commit(Selection(0, ("summary-v1",))))
        with self.assertRaisesRegex(ValueError, "失效"):
            store.commit(Selection(1, ("lang", "summary-v1")))
        self.assertIsNone(store.context)

    def test_version_changes_twice(self):
        def script(retries, prepare, commit):
            self.assertEqual(retries, 2)
            self.assertFalse(commit(prepare()))
            self.assertFalse(commit(prepare()))
            return commit(prepare())

        policy = Policies(memory_heads=Mock(return_value={}), attach_memory=script,
                          memory_hits=Mock(side_effect=[("summary-v1",), ("lang",), ("summary-v3",)]))
        self.assertEqual(play(policy, "attach-again"),
                         ("stale 0->1", "stale 1->2", "attached revision=2", "用中文短段落回答"))
        self.assertEqual([len(c.args[1]) for c in policy.memory_heads.call_args_list], [3, 4, 5])

    def test_no_extra_read_on_exhaustion(self):
        def script(retries, prepare, commit):
            commit(prepare())
            prepare()

        policy = Policies(memory_heads=Mock(return_value={}), attach_memory=script,
                          memory_hits=Mock(return_value=("lang",)))
        with self.assertRaisesRegex(ValueError, "预算"):
            play(policy, "attach-once")
        policy.memory_hits.assert_called_once()

    def test_false_requires_actual_attempts(self):
        with self.assertRaisesRegex(ValueError, "尚未用尽"):
            play(Policies(attach_memory=Mock(return_value=False)), "attach-exhaust")

    def test_empty_selection_is_a_successful_commit(self):
        store = Store(0)
        self.assertTrue(store.commit(Selection(0, ())))
        self.assertEqual(store.context, ())
        with self.assertRaisesRegex(ValueError, "重复"):
            store.commit(Selection(0, ("lang",)))
