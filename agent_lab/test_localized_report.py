import unittest
from unittest.mock import Mock

from .localized_report import INCOMPLETE, REPORT, Selection, play, render
from .preferences import Choice
from .runtime import Policies


class LocalizedReportTests(unittest.TestCase):
    def test_web_preferences_reach_templates(self):
        hook = Mock(return_value=Selection("英文", ("finding", "detail", "limit")))
        resolve = Mock(return_value={"language": Choice("英文", "memory"), "style": Choice("表格", "memory")})
        lines = play(Policies(resolve_preferences=resolve, localize_report=hook), "local-web")
        hook.assert_called_once_with(REPORT, "英文", "表格")
        self.assertEqual(lines[0], "| Diagnosis |")
        self.assertIn("may be full [3,4,2]", lines[2])
        self.assertIn("unconfirmed", lines[-1])

    def test_short_report_keeps_original_references(self):
        hook = Mock(return_value=Selection("英文", ("finding", "limit")))
        self.assertEqual(play(Policies(localize_report=hook), "local-short"),
                         ("The disk may be full [3,4,2]. The cause of the outage is unconfirmed.",))
        self.assertIn("限制说明", play(Policies(), "local-demo")[0])

    def test_invalid_selections_never_reach_output(self):
        for keys in (("finding",), ("limit", "finding"), ("finding", "limit", "limit"),
                     ("finding", "limit", "invented")):
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                render(REPORT, Selection("英文", keys), "列表")
        with self.assertRaisesRegex(ValueError, "缺少译文"):
            render(INCOMPLETE, Selection("英文", ("finding", "limit")), "列表")
        self.assertEqual(render(INCOMPLETE, Selection("中文", ("finding", "detail", "limit")), "列表"),
                         ("- 疑似磁盘已满 [3,4,2]", "- 磁盘使用率为 100% [2]", "- 尚未确认停机原因"))
