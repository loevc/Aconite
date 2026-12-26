"""检查练习之间的导入隔离，不依赖学员当前的实现进度。"""

from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import Mock, patch

from . import __main__ as cli


class CliTest(unittest.TestCase):
    def test_invalid_graph_needs_only_preflight(self):
        lesson = Mock(HOOK="validate", solve=Mock(return_value="cycle"))
        output = StringIO()
        with patch.object(cli, "import_module", return_value=lesson) as loader, redirect_stdout(output):
            self.assertEqual(cli.main("practice", "cycle"), 0)
        loader.assert_called_once_with(".lab13_validate", "agent_lab")
        self.assertIn("计划拒绝 cycle", output.getvalue())

    def test_import_error_reports_the_lesson(self):
        output = StringIO()
        with patch.object(cli, "import_module", side_effect=SyntaxError("oops")), redirect_stdout(output):
            self.assertEqual(cli.main("12"), 1)
        self.assertIn("lab12_ready.py SyntaxError", output.getvalue())

    def test_scenario_dependencies(self):
        self.assertEqual(cli.lesson_numbers("leaf"), {2, 3, 4, 6, 12, 13, 14})
        self.assertEqual(cli.lesson_numbers("plan"), {2, 3, 4, 12, 13})
        self.assertEqual(cli.lesson_numbers("replay"), {1, 2, 3, 4, 5, 6, 11})
        self.assertEqual(cli.lesson_numbers("cite"), {1, 2, 3, 4, 5, 8, 9, 10})
        self.assertIn(7, cli.lesson_numbers("resume"))
        self.assertIn(6, cli.lesson_numbers("timeout"))
        self.assertNotIn(10, cli.lesson_numbers("search"))
