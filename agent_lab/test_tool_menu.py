import json
from unittest import TestCase
from unittest.mock import Mock

from .runtime import Policies
from .tool_menu import DEFS, play


class ToolMenuTests(TestCase):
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
