import unittest
from unittest.mock import Mock

from .localized_report import (CANCEL, CHANGE, DELIVERIES, FIRST, INCOMPLETE, LATER, REPORT,
                               Delivery, Selection, SendResult, play, render)
from .preferences import Choice
from .runtime import Policies


class LocalizedReportTests(unittest.TestCase):
    def test_lookup_after_initial_timeout_reaches_original_third_page(self):
        def initial(revision, messages, attempt):
            self.assertEqual(attempt(revision, 1, messages[0]), "sent")
            self.assertEqual(attempt(revision, 2, messages[1]), "unknown")
            return SendResult(1, "unknown")

        def query(key, budget, lookup):
            self.assertEqual(lookup(key).status, "pending")
            return lookup(key).status

        def resume(key, messages, outcome, deliver, send):
            self.assertEqual(outcome, "sent")
            self.assertEqual(send(type(key)("d7", 4, 3), messages[2]), "unknown")
            return SendResult(2, "unknown")

        policy = Policies(deliver_pages=initial, locate_page=query, resume_pages=resume)
        lines = play(policy, "local-resume-lost")
        self.assertEqual(lines[-2:], ("续发原第 3 页 unknown", "累计确认 2/3 页，状态 unknown"))

    def test_unresolved_resume_does_not_need_sender(self):
        def query(key, budget, lookup):
            for _ in range(budget):
                self.assertIsNone(lookup(key))
            return "unknown"

        resume = Mock(return_value=SendResult(1, "unknown"))
        lines = play(Policies(locate_page=query, resume_pages=resume), "local-resume-wait")
        self.assertIn("1/3", lines[-1])
        with self.assertRaisesRegex(ValueError, "禁止启动"):
            resume.call_args.args[3](4, (), Mock())

    def test_resume_rejects_relative_page_and_false_progress(self):
        def query(key, budget, lookup):
            lookup(key)
            return lookup(key).status

        def wrong_page(key, messages, outcome, deliver, send):
            send(type(key)(key.delivery, key.revision, 1), messages[1])

        for hook in (wrong_page, Mock(return_value=SendResult(3, "done"))):
            policy = Policies(locate_page=query, resume_pages=hook, deliver_pages=Mock())
            with self.assertRaises(ValueError):
                play(policy, "local-resume-unsent")

    def test_resume_preserves_progress_when_revision_changes(self):
        def query(key, budget, lookup):
            lookup(key)
            return lookup(key).status

        def script(key, messages, outcome, deliver, send):
            self.assertEqual(outcome, "not_sent")
            self.assertEqual(send(key, messages[1]), "sent")
            self.assertEqual(send(type(key)("d7", 4, 3), messages[2]), "stale")
            return SendResult(2, "stale")

        lines = play(Policies(locate_page=query, resume_pages=script, deliver_pages=Mock()), "local-resume-race")
        self.assertIn("2/3 页，状态 stale", lines[-1])

    def test_unresolved_lookup_does_not_advance_confirmed_pages(self):
        for case, count, outcome in (("missing", 3, "unknown"), ("other", 1, "mismatch"),
                                     ("unsent", 2, "not_sent")):
            def script(key, budget, read):
                for _ in range(count):
                    read(key)
                return outcome

            with self.subTest(case=case):
                trace = play(Policies(locate_page=script), "local-locate-" + case)
                self.assertIn("累计确认 1 页", trace[-1])
                self.assertEqual(len(trace), count + 1)

    def test_lost_page_lookup_never_restarts_delivery(self):
        def send(revision, messages, attempt):
            attempt(revision, 1, messages[0])
            attempt(revision, 2, messages[1])
            return SendResult(1, "unknown")

        def lookup(key, budget, read):
            self.assertEqual((key.delivery, key.number, budget), ("d7", 2, 3))
            self.assertEqual(read(key).status, "pending")
            return read(key).status

        policy = Policies(deliver_pages=Mock(side_effect=send), locate_page=lookup)
        trace = play(policy, "local-locate-flow")
        self.assertIn("累计确认 2 页", trace[-1])
        policy.deliver_pages.assert_called_once()
        self.assertNotIn("样例正文丙", trace)

    def test_lookup_rejects_false_confirmation_or_extra_reads(self):
        def wrong_receipt(key, budget, read):
            return read(key).status

        def extra(key, budget, read):
            for _ in range(budget + 1):
                read(key)

        for hook, case in ((wrong_receipt, "other"), (extra, "missing"), (Mock(return_value="sent"), "late")):
            with self.subTest(case=case), self.assertRaises(ValueError):
                play(Policies(locate_page=hook), "local-locate-" + case)

    def test_unknown_delivery_shows_only_confirmed_pages(self):
        def script(revision, messages, send):
            self.assertEqual(send(revision, 1, messages[0]), "sent")
            self.assertEqual(send(revision, 2, messages[1]), "unknown")
            return SendResult(1, "unknown")

        lines = play(Policies(deliver_pages=script), "local-send-lost")
        self.assertEqual(lines[-1], "样例正文甲")
        self.assertIn("1/3", lines[-2])
        self.assertNotIn("样例正文乙", lines)

    def test_send_guard_rejects_retries_and_unconfirmed_success(self):
        def retry(revision, messages, send):
            send(revision, 1, messages[0])
            send(revision, 1, messages[0])

        for script in (retry, lambda r, m, send: send(r + 1, 1, m[0]),
                       lambda r, m, send: send(r, 2, m[1]), Mock(return_value=SendResult(3, "done"))):
            with self.assertRaises(ValueError):
                play(Policies(deliver_pages=script), "local-send-before")

    def test_refill_to_delivery_stops_at_revision_change(self):
        def collect(plan, fetch, inspect):
            a, b = plan
            first = fetch(a)
            inspect(a, first)
            second = fetch(b)
            inspect(b, second)
            return first.events + second.events

        def send(revision, messages, attempt):
            self.assertEqual(attempt(revision, 1, messages[0]), "sent")
            self.assertEqual(attempt(revision, 2, messages[1]), "stale")
            return SendResult(1, "stale")

        pages = tuple(Selection("中文", ("finding", key, "limit")) for key in ("detail", "volume", "probe"))
        policy = Policies(reply_gaps=Mock(return_value=((2, 2), (4, 4))),
                          plan_refill=Mock(return_value=((2, 2), (4, 4))), collect_refills=collect,
                          inspect_refill=Mock(return_value="accept"), reconcile_replies=lambda *args: args[-1][2],
                          resume_delivery=Mock(return_value=Delivery(101, 3, False)),
                          plan_delivery=lambda *args: "pages" if args[-1]("pages") == 3 else "stop",
                          paginate_report=Mock(return_value=pages), deliver_pages=send)
        trace = play(policy, "local-send-race")
        self.assertIn("第 2 页 stale", trace)
        self.assertIn("[1/3]", trace[-1])
        self.assertNotIn("[2/3]", "".join(trace))

        def complete(revision, messages, attempt):
            self.assertEqual([attempt(revision, n, body) for n, body in enumerate(messages, 1)], ["sent"] * 3)
            return SendResult(3, "done")

        policy.deliver_pages = complete
        trace = play(policy, "local-send-flow")
        self.assertIn("已确认 3/3 页，状态 done", trace)
        self.assertIn("[3/3]", trace[-1])

    def test_collection_review_receives_both_verified_records(self):
        def script(plan, fetch, inspect):
            first = fetch(plan[0])
            inspect(plan[0], first)
            last = fetch(plan[1])
            inspect(plan[1], last)
            return first.events + last.events

        policy = Policies(reply_gaps=Mock(return_value=((2, 2), (4, 4))),
                          plan_refill=Mock(return_value=((2, 2), (4, 4))),
                          inspect_refill=Mock(return_value="accept"), collect_refills=script,
                          reconcile_replies=Mock(return_value=CANCEL))
        trace = play(policy, "local-collect-review")
        self.assertIn("cancel", trace[-1])
        self.assertEqual([e.seq for e in policy.reconcile_replies.call_args.args[-1]], [1, 3, 5, 2, 4])

    def test_unsealed_first_page_blocks_second_read(self):
        def overread(plan, fetch, inspect):
            inspect(plan[0], fetch(plan[0]))
            fetch(plan[1])

        policy = Policies(reply_gaps=Mock(return_value=((2, 2), (4, 4))),
                          plan_refill=Mock(return_value=((2, 2), (4, 4))),
                          inspect_refill=Mock(return_value="partial"), collect_refills=overread)
        with self.assertRaisesRegex(ValueError, "提前读取"):
            play(policy, "local-collect-early")
        policy.inspect_refill.assert_called_once()

    def test_collection_never_exposes_partial_batch(self):
        def script(plan, fetch, inspect):
            inspect(plan[0], fetch(plan[0]))
            return inspect(plan[1], fetch(plan[1]))

        policy = Policies(reply_gaps=Mock(return_value=((2, 2), (4, 4))),
                          plan_refill=Mock(return_value=((2, 2), (4, 4))),
                          inspect_refill=Mock(side_effect=["accept", "conflict"]),
                          collect_refills=script, reconcile_replies=Mock())
        trace = play(policy, "local-collect-late")
        self.assertIn("本批未交付", trace[-1])
        policy.reconcile_replies.assert_not_called()

    def test_collection_enforces_order_and_complete_handoff(self):
        policy = Policies(reply_gaps=Mock(return_value=((2, 2), (4, 4))),
                          plan_refill=Mock(return_value=((2, 2), (4, 4))),
                          inspect_refill=Mock(return_value="accept"), reconcile_replies=Mock())
        for script in (lambda plan, fetch, inspect: (fetch(plan[0]), fetch(plan[1])),
                       lambda plan, fetch, inspect: (CANCEL,)):
            policy.collect_refills = script
            with self.assertRaises(ValueError):
                play(policy, "local-collect-review")
        policy.reconcile_replies.assert_not_called()

    def test_checked_page_keeps_duplicates_for_reconciliation(self):
        policy = Policies(inspect_refill=Mock(return_value="accept"), reconcile_replies=Mock(return_value=CANCEL))
        self.assertIn("cancel", play(policy, "local-check-review")[0])
        question, revision, span, cached, page = policy.inspect_refill.call_args.args
        self.assertEqual((question, revision, span), ("q7", 4, (2, 4)))
        self.assertEqual([e.seq for e in page.events], [4, 2, 3, 2])
        policy.reconcile_replies.assert_called_once_with("q7", 4, 5, cached + page.events)

    def test_unverified_page_never_reaches_review(self):
        for status in ("reject", "conflict", "partial"):
            policy = Policies(inspect_refill=Mock(return_value=status), reconcile_replies=Mock())
            play(policy, "local-check-review")
            policy.reconcile_replies.assert_not_called()
        for suffix in ("hole", "drift", "short", "stale"):
            with self.subTest(suffix=suffix), self.assertRaises(ValueError):
                play(Policies(inspect_refill=Mock(return_value="accept")), "local-check-" + suffix)

    def test_refill_preserves_reread_for_content_review(self):
        policy = Policies(reply_gaps=Mock(return_value=((2, 2), (4, 4))),
                          plan_refill=Mock(return_value=((2, 4),)), reconcile_replies=Mock(return_value=CANCEL))
        trace = play(policy, "local-refill-review")
        self.assertEqual(trace[:2], ("读取 [2,4]", "重读 1 条"))
        self.assertIn("cancel", trace[-1])
        policy.plan_refill.assert_called_once_with(((2, 2), (4, 4)), 3, 1)
        self.assertEqual([e.seq for e in policy.reconcile_replies.call_args.args[-1]], [1, 3, 5, 2, 3, 4])

    def test_invalid_refill_never_reaches_review(self):
        for plan in (((2, 2),), ((2, 2), (4, 4)), ((1, 4),), ((2, 5),), ((True, 2),)):
            policy = Policies(reply_gaps=Mock(return_value=((2, 2), (4, 4))),
                              plan_refill=Mock(return_value=plan), reconcile_replies=Mock())
            with self.subTest(plan=plan), self.assertRaises(ValueError):
                play(policy, "local-refill-review")
            policy.reconcile_replies.assert_not_called()

    def test_insufficient_refill_budget(self):
        policy = Policies(reply_gaps=Mock(return_value=((2, 2), (4, 4))), plan_refill=Mock(return_value=None))
        self.assertIn("未读取", play(policy, "local-refill-stop")[0])

    def test_open_empty_and_missing_batches_do_not_resume(self):
        gaps = Mock(side_effect=[None, (), ((3, 5),)])
        policy = Policies(reply_gaps=gaps, reconcile_replies=Mock())
        self.assertIn("等待", play(policy, "local-seal-open")[0])
        gaps.assert_called_with(None, (1, 2))
        self.assertIn("没有回复", play(policy, "local-seal-empty")[0])
        self.assertEqual(play(policy, "local-seal-tail"), ("请求补取闭区间 [3,5]",))
        policy.reconcile_replies.assert_not_called()

    def test_gap_validation_rejects_incomplete_and_split_intervals(self):
        sparse = Mock(return_value=((2, 2), (4, 6), (8, 9)))
        self.assertEqual(play(Policies(reply_gaps=sparse), "local-seal-sparse"),
                         ("请求补取闭区间 [2,2]", "请求补取闭区间 [4,6]", "请求补取闭区间 [8,9]"))
        sparse.assert_called_once_with(9, (3, 1, 3, 7))
        for gaps in (None, (), ((3, 3), (4, 5)), ((2, 5),), ((3, 6),), ((3, 4),), ((True, 5),)):
            with self.subTest(gaps=gaps), self.assertRaises(ValueError):
                play(Policies(reply_gaps=Mock(return_value=gaps)), "local-seal-tail")

    def test_sealed_batch_preserves_event_order_for_review(self):
        policy = Policies(reply_gaps=Mock(return_value=()), reconcile_replies=Mock(return_value=CANCEL))
        self.assertIn("cancel", play(policy, "local-seal-review")[0])
        policy.reply_gaps.assert_called_once_with(3, (3, 2, 1))
        policy.reconcile_replies.assert_called_once_with("q7", 4, 3, (LATER, CANCEL, FIRST))

    def test_cancelled_batch_stops_before_planning(self):
        reconcile = Mock(return_value=CANCEL)
        policy = Policies(reconcile_replies=reconcile, resume_delivery=Mock(return_value="cancel"),
                          plan_delivery=Mock())
        self.assertIn("已取消", play(policy, "local-batch-stop")[0])
        reconcile.assert_called_once_with("q7", 4, 3, (LATER, FIRST, CANCEL))
        self.assertEqual(policy.resume_delivery.call_args.args[-1], CANCEL.reply)
        policy.plan_delivery.assert_not_called()

    def test_batch_rejects_gaps_and_resurrection(self):
        for case, event in (("gap", FIRST), ("change", LATER), ("stop", LATER), ("stop", FIRST), ("vague", FIRST)):
            policy = Policies(reconcile_replies=Mock(return_value=event), resume_delivery=Mock())
            with self.subTest(case=case), self.assertRaises(ValueError):
                play(policy, "local-batch-" + case)
            policy.resume_delivery.assert_not_called()
        self.assertIn("等待", play(Policies(reconcile_replies=Mock(return_value=None)), "local-batch-gap")[0])

    def test_changed_reply_is_forwarded_once(self):
        policy = Policies(reconcile_replies=Mock(return_value=CHANGE), resume_delivery=Mock(return_value="clarify"))
        play(policy, "local-batch-resume")
        policy.resume_delivery.assert_called_once_with("q7", 4, DELIVERIES["local-route-ask"], 3, CHANGE.reply)

    def test_full_reply_replans_three_pages_without_summary(self):
        def plan(limits, full, minimum, probe):
            self.assertEqual(limits, Delivery(101, 3, False))
            self.assertEqual(probe("pages"), 3)
            return "pages"

        pages = tuple(Selection("中文", ("finding", key, "limit")) for key in ("detail", "volume", "probe"))
        policy = Policies(resume_delivery=Mock(return_value=Delivery(101, 3, False)), plan_delivery=plan,
                          paginate_report=Mock(return_value=pages), fit_report=Mock())
        lines = play(policy, "local-reply-full")
        self.assertEqual(len(lines), 3)
        self.assertIn("[3/3]", lines[-1])
        policy.fit_report.assert_not_called()

    def test_reply_only_changes_this_delivery(self):
        def plan(limits, full, minimum, probe):
            probe("summary")
            return "summary"

        resume = Mock(return_value=Delivery(101, 2, True))
        policy = Policies(resume_delivery=resume, plan_delivery=plan,
                          fit_report=Mock(return_value=Selection("中文", ("finding", "limit"))))
        self.assertIn("尚未确认", play(policy, "local-reply-summary")[0])
        self.assertEqual(resume.call_args.args[2:4], (Delivery(101, 2, False), 3))
        self.assertFalse(DELIVERIES["local-route-ask"].allow_summary)

    def test_reply_cannot_expand_both_permissions_or_reuse_old_consent(self):
        for case, result in (("old", Delivery(101, 2, True)), ("changed", Delivery(101, 2, True)),
                             ("full", Delivery(101, 3, True)), ("summary", Delivery(102, 2, True)),
                             ("vague", Delivery(101, 2, True)), ("cancel", Delivery(101, 3, False))):
            policy = Policies(resume_delivery=Mock(return_value=result), plan_delivery=Mock())
            with self.subTest(case=case), self.assertRaises(ValueError):
                play(policy, "local-reply-" + case)
            policy.plan_delivery.assert_not_called()

    def test_reply_notice_does_not_plan_messages(self):
        policy = Policies(resume_delivery=Mock(return_value="clarify"), plan_delivery=Mock())
        self.assertIn("请选择", play(policy, "local-reply-vague")[0])
        policy.plan_delivery.assert_not_called()

    def test_direct_report_uses_no_page_header(self):
        policy = Policies(plan_delivery=Mock(return_value="direct"))
        lines = play(policy, "local-route-direct")
        self.assertEqual(len(lines), 1)
        self.assertEqual(len(lines[0].encode()), 126)
        self.assertEqual(policy.plan_delivery.call_args.args[1:3], (126, 55))

    def test_trial_pages_stay_private_when_summary_chosen(self):
        pages = tuple(Selection("中文", ("finding", key, "limit")) for key in ("detail", "volume", "probe"))

        def choose(limits, full, minimum, probe):
            self.assertEqual(probe("pages"), 3)
            self.assertEqual(probe("summary"), 1)
            return "summary"

        policy = Policies(plan_delivery=choose, paginate_report=Mock(return_value=pages),
                          fit_report=Mock(return_value=Selection("中文", ("finding", "limit"))))
        lines = play(policy, "local-route-summary")
        self.assertEqual(len(lines), 1)
        self.assertNotIn("[1/3]", lines[0])
        policy.fit_report.assert_called_once()

        def over_limit(limits, full, minimum, probe):
            probe("pages")
            return "pages"

        policy.plan_delivery = over_limit
        with self.assertRaisesRegex(ValueError, "条数"):
            play(policy, "local-route-summary")

    def test_router_cannot_bypass_permission_or_validation(self):
        fit = Mock()
        policy = Policies(plan_delivery=lambda *args: args[-1]("summary"), fit_report=fit)
        with self.assertRaisesRegex(ValueError, "未允许"):
            play(policy, "local-route-ask")
        fit.assert_not_called()
        for decision in ("direct", "summary", "pages"):
            with self.assertRaises(ValueError):
                play(Policies(plan_delivery=Mock(return_value=decision)), "local-route-stop")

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
