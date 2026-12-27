"""检查练习之间的导入隔离，不依赖学员当前的实现进度。"""

from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import Mock, patch

from . import __main__ as cli


class CliTest(unittest.TestCase):
    def test_three_digit_lesson_is_independently_runnable(self):
        lesson = Mock(HOOK="orchestrate")
        with patch.object(cli, "import_module", return_value=lesson) as loader, redirect_stdout(StringIO()):
            self.assertEqual(cli.main("100"), 0)
        loader.assert_called_once_with(".lab100_orchestrate", "agent_lab")
        self.assertEqual(cli.lesson_numbers("ticket-full"), {98, 99, 100})

    def test_progress_continues_after_errors(self):
        output = StringIO()
        pending = Mock()
        pending.check.side_effect = NotImplementedError
        with patch.object(cli, "import_module", side_effect=[SyntaxError("oops"), pending, Mock()]), \
                redirect_stdout(output):
            self.assertEqual(cli.main("progress", "review"), 1)
        self.assertIn("共 3 题，通过 1，待补全 1，未通过 1", output.getvalue())
        self.assertIn("python -m agent_lab 16", output.getvalue())

    def test_pending_progress_does_not_run_scenario(self):
        lesson = Mock()
        lesson.check.side_effect = NotImplementedError
        with patch.object(cli, "import_module", return_value=lesson) as loader, \
                patch.object(cli.catalog, "play") as play, redirect_stdout(StringIO()):
            self.assertEqual(cli.main("progress", "catalog"), 0)
        loader.assert_called_once_with(".lab25_pack", "agent_lab")
        play.assert_not_called()

    def test_lesson_number_order_extends_past_99(self):
        folder = Mock()
        folder.glob.return_value = [cli.Path(name) for name in
                                    ("lab100_next.py", "lab99_last.py", "lab01_first.py", "lab.py")]
        self.assertEqual([n for n, _ in cli.lesson_paths(folder)], [1, 99, 100])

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
