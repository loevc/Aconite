import unittest
from unittest.mock import Mock

from .localized_report import INCOMPLETE, REPORT, Selection, play, render
from .preferences import Choice
from .runtime import Policies


class LocalizedReportTests(unittest.TestCase):
    def test_pages_repeat_limits_and_count_headers(self):
        first = Selection("中文", ("finding", "detail", "limit"))
        last = Selection("中文", ("finding", "volume", "probe", "limit"))
        policy = Policies(paginate_report=Mock(return_value=(first, last)))
        messages = play(policy, "local-pages-two")
        self.assertEqual([len(m.encode()) for m in messages], [91, 102])
        for index, message in enumerate(messages, 1):
            self.assertTrue(message.startswith(f"[{index}/2]\n"))
            self.assertIn("[3,4,2]", message)
            self.assertIn("尚未确认", message)
        with self.assertRaisesRegex(ValueError, "超过"):
            play(policy, "local-pages-three")

    def test_invalid_page_plans_emit_no_partial_report(self):
        first = Selection("中文", ("finding", "detail", "limit"))
        last = Selection("中文", ("finding", "volume", "probe", "limit"))
        for plan in ((), (first,), (last, first), (first, first, last),
                     (Selection("中文", ("finding", "detail")), last)):
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                play(Policies(paginate_report=Mock(return_value=plan)), "local-pages-two")
        self.assertEqual(play(Policies(paginate_report=Mock(return_value=None)), "local-pages-stop"),
                         ("暂停发送，无法完整分页",))

    def test_delivery_budget_counts_encoded_lines(self):
        hook = Mock(return_value=Selection("中文", ("finding", "limit")))
        lines = play(Policies(fit_report=hook), "local-fit-exact")
        actual = len("\n".join(lines[1:]).encode("utf-8"))
        self.assertEqual(actual, hook.call_args.args[-1])
        self.assertIn("[3,4,2]", lines[1])
        self.assertIn("尚未确认", lines[-1])
        self.assertIn("表格", play(Policies(), "local-fit-demo")[0])

    def test_delivery_stops_before_partial_output(self):
        for case in ("local-fit-small", "local-fit-table"):
            lines = play(Policies(fit_report=Mock(return_value=None)), case)
            self.assertEqual(len(lines), 1)
            self.assertIn("暂停发送", lines[0])
        for result in (None, Selection("英文", ("finding", "limit")), Selection("中文", ("finding",)),
                       Selection("中文", ("finding", "detail", "limit"))):
            with self.subTest(result=result), self.assertRaises(ValueError):
                play(Policies(fit_report=Mock(return_value=result)), "local-fit-exact")

    def test_delivery_cannot_restore_filtered_parts(self):
        available = Selection("英文", ("finding", "volume", "probe", "limit"))
        fit = Mock(return_value=Selection("英文", ("finding", "detail", "limit")))
        with self.assertRaisesRegex(ValueError, "未选内容"):
            play(Policies(localize_report=Mock(return_value=available), fit_report=fit), "local-fit-en")
        self.assertEqual(fit.call_args.args[1], available)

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
