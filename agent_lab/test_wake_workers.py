import sqlite3
import unittest
from concurrent.futures import Future
from contextlib import closing
from dataclasses import astuple
from threading import get_ident
from unittest.mock import Mock

from .evidence_journal import PROBE_INTENT, PROBE_RESULT, create_intents, create_journal, create_wakeups, wakeups
from .page_inbox import inbox
from .runtime import Policies
from .wake_workers import (CompletionInbox, QueryHandle, WakeLease, create_leases, guarded_commit,
                           leases, notify_on_done, play, take_once)


class WakeWorkerTests(unittest.TestCase):
    def test_remap_keeps_ticket_ids_after_authorization_filter(self):
        from .report_verdict import Finding

        def project(db, ticket, trace, options):
            kind, = db.execute("SELECT kind FROM receipts WHERE seq=?", (ticket.seq,)).fetchone()
            return {1: Finding(trace, "audit", kind), 2: None, 3: Finding(trace, "gateway", kind),
                    4: Finding(trace, "probe", kind)}[ticket.seq]

        def script(trace, slots, weigh):
            self.assertEqual(slots[1], (14, None))
            self.assertEqual([item[0] for item in slots[:3]], [71, 14, 42])
            if len(slots) == 4:
                weigh(trace, (slots[0][1], slots[2][1], slots[3][1]))
                return "conflict", (42, 63)
            weigh(trace, (slots[0][1], slots[2][1]))
            return "supported", (42, 71)

        weigh = Mock(side_effect=[("supported", (2, 1)), ("conflict", (2, 3))])
        policy = Policies(project_ruling=project, weigh_reports=weigh, remap_verdict=script)
        self.assertEqual(play(policy, "trace-remap-flow")[-1], "工单引用 #42、#71")
        self.assertEqual(play(policy, "trace-remap-conflict")[-1], "工单引用 #42、#63")
        self.assertEqual(weigh.call_count, 2)

    def test_remap_refuses_raw_indices_and_premature_rejection(self):
        def raw(trace, slots, weigh):
            return weigh(trace, (slots[0][1], slots[3][1]))

        for case in ("trace-remap-gaps", "trace-remap-invalid"):
            with self.assertRaisesRegex(ValueError, "原工单编号"):
                play(Policies(remap_verdict=raw), case)
        with self.assertRaisesRegex(ValueError, "提前退出"):
            play(Policies(remap_verdict=Mock(side_effect=ValueError("提前退出"))), "trace-remap-invalid")

    def test_remap_invalid_scene_supplies_zero(self):
        def reject(trace, slots, weigh):
            self.assertEqual(weigh(trace, (slots[0][1], slots[3][1])), ("supported", (2, 0)))
            raise ValueError("非法序号")

        self.assertIn("已拒绝", play(Policies(remap_verdict=reject), "trace-remap-invalid")[0])

    def test_project_accepted_result_changes_diagnosis(self):
        from .report_verdict import ANSWERS, Finding, RULE, TIMEOUT

        for kind, verdict, refs in (("pass", ("symptom", (1,)), "引用 1"),
                                    ("drop", ("supported", (3, 2)), "引用 3、2")):
            finding = Finding("t7", "probe", kind)

            def project(db, ticket, trace, options):
                self.assertTrue(db.in_transaction)
                self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
                self.assertEqual(db.execute("SELECT kind FROM receipts").fetchone(), (kind,))
                return finding

            weigh = Mock(return_value=verdict)
            lines = play(Policies(project_ruling=project, weigh_reports=weigh), "trace-project-" + kind)
            weigh.assert_called_once_with("t7", (TIMEOUT.finding, RULE.finding, finding))
            self.assertEqual(lines, (ANSWERS[verdict[0]], refs))

    def test_project_stops_before_diagnosis_on_missing_or_different_evidence(self):
        for case in ("trace-project-pending", "trace-project-drift"):
            weigh = Mock(side_effect=AssertionError("不应归因"))
            policy = Policies(project_ruling=Mock(return_value=None), weigh_reports=weigh)
            self.assertIn("等待复核", play(policy, case)[0])
            weigh.assert_not_called()

    def test_project_refuses_unfiltered_review_text(self):
        policy = Policies(project_ruling=Mock(return_value="内部备注"), weigh_reports=Mock())
        with self.assertRaisesRegex(ValueError, "采集源"):
            play(policy, "trace-project-pass")
        policy.weigh_reports.assert_not_called()

    def test_verdict_stale_requires_unchanged_evidence(self):
        def reject(db, request, promote):
            self.assertEqual(request.first_ended, 26)
            self.assertEqual(db.execute("SELECT ended FROM staged_replies").fetchone(), (25,))
            return "review"

        self.assertIn("证据变化", play(Policies(apply_ruling=reject), "trace-verdict-stale")[0])

    def test_verdict_detects_partial_commit_and_checks_final_audit(self):
        from dataclasses import replace

        def script(db, request, promote):
            db.execute("DELETE FROM reply_conflicts")
            db.execute("UPDATE staged_replies SET ended=27, kind='drop'")
            return promote(db, PROBE_INTENT, replace(PROBE_RESULT, ended=27, kind="drop"))

        with self.assertRaisesRegex(ValueError, "保留外层"):
            play(Policies(apply_ruling=script), "trace-verdict-rollback")

        def record(db, request):
            db.execute("INSERT INTO reply_rulings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", request.fields())
            return "recorded"

        def fence(db, lease, now, apply):
            return apply(db, lease.ticket) if now == 38 else "fenced"

        def persist(db, ticket, reply, settle):
            db.execute("INSERT INTO settlements VALUES ('run-7',2,'probe-log',1,27,'ok','drop')")
            db.execute("INSERT INTO receipts SELECT * FROM staged_replies")
            db.execute("DELETE FROM staged_replies")
            db.execute("DELETE FROM intents")
            return "settled"

        policy = Policies(record_ruling=record, fence_wakeup=fence, promote_staged=persist,
                          settle_evidence=Mock(), apply_ruling=script)
        self.assertIn("重复写入被拒绝", play(policy, "trace-verdict-flow")[0])

    def test_ruling_race_replays_winning_request(self):
        requests = []
        workers = set()

        def script(db, request):
            requests.append(request)
            if len(requests) <= 2:
                workers.add(get_ident())
            if len(requests) == 1:
                db.execute("INSERT INTO reply_rulings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", request.fields())
                return "recorded"
            return "locked" if len(requests) == 2 else "duplicate"

        lines = play(Policies(record_ruling=script), "trace-ruling-race")
        self.assertEqual(len(workers), 2)
        self.assertNotEqual(requests[0].choice, requests[1].choice)
        self.assertEqual(requests[0], requests[2])
        self.assertIn("结算继续受限", lines[-1])

    def test_ruling_rejects_outdated_page(self):
        def stale(db, request):
            self.assertEqual(request.rival_ended, 27)
            self.assertEqual(db.execute("SELECT ended FROM reply_conflicts").fetchone(), (28,))
            return "stale"

        self.assertIn("旧页面", play(Policies(record_ruling=stale), "trace-ruling-stale")[0])

    def test_ruling_cannot_be_replaced_by_sql(self):
        from .reply_staging import Ruling, create_rulings

        request = Ruling(PROBE_INTENT, 26, "pass", 27, "drop", "甲", "first", "核对")
        with closing(sqlite3.connect(":memory:")) as db:
            create_rulings(db)
            db.execute("INSERT INTO reply_rulings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", request.fields())
            for sql in ("UPDATE reply_rulings SET choice='rival'", "DELETE FROM reply_rulings",
                        "INSERT OR REPLACE INTO reply_rulings SELECT * FROM reply_rulings"):
                with self.assertRaisesRegex(sqlite3.IntegrityError, "immutable ruling"):
                    db.execute(sql)
            self.assertEqual(db.execute("SELECT * FROM reply_rulings").fetchall(), [request.fields()])

    def test_ruling_flow_keeps_conflicting_evidence(self):
        tables = iter(["staged_replies", "reply_conflicts"])

        def stage(db, ticket, reply):
            table = next(tables)
            db.execute(f"INSERT INTO {table} VALUES (?,?,?,?,?,?,?,?)", (*astuple(ticket), reply.ended, reply.kind))
            return "staged" if table == "staged_replies" else "conflict"

        outcomes = iter(["recorded", "duplicate"])

        def record(db, request):
            outcome = next(outcomes)
            if outcome == "recorded":
                db.execute("INSERT INTO reply_rulings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", request.fields())
            return outcome

        policy = Policies(stage_reply=stage, record_ruling=record)
        self.assertIn("两份证据仍在", play(policy, "trace-ruling-flow")[-1])

    def test_staging_races_preserve_first_writer(self):
        for scenario, second, expected in (("repeat", "duplicate", "仅写入一次"),
                                            ("conflict", "conflict", "转复核")):
            script = iter(["staged", second, "review"])
            workers = set()

            def stage(db, ticket, reply):
                status = next(script)
                if status != "review":
                    workers.add(get_ident())
                values = (*astuple(PROBE_INTENT), 26, reply.kind)
                if status == "staged":
                    db.execute("INSERT INTO staged_replies VALUES (?,?,?,?,?,?,?,?)", values)
                if status == "conflict":
                    db.execute("INSERT INTO reply_conflicts VALUES (?,?,?,?,?,?,?,?)", values)
                return status

            self.assertIn(expected, play(Policies(stage_reply=stage), "trace-stage-" + scenario)[0])
            self.assertEqual(len(workers), 2)

    def test_conflict_blocks_only_matching_settlement_after_reopen(self):
        from .reply_staging import create_conflicts

        with inbox() as path:
            with closing(sqlite3.connect(path)) as db, db:
                create_journal(db)
                create_conflicts(db)
                db.execute("INSERT INTO reply_conflicts VALUES (?,?,?,?,?,?,?,?)",
                           (*astuple(PROBE_INTENT), 26, "drop"))
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("INSERT INTO settlements VALUES ('other',2,'probe-log',1,26,'ok','pass')")
                with self.assertRaisesRegex(sqlite3.IntegrityError, "unresolved reply conflict"):
                    db.execute("INSERT INTO settlements VALUES ('run-7',2,'probe-log',1,26,'ok','pass')")
                self.assertEqual(db.execute("SELECT run_id FROM settlements").fetchall(), [("other",)])

    def test_staged_flow_checks_lease_twice(self):
        ticks = []

        def fence(db, lease, now, apply):
            ticks.append(now)
            return apply(db, lease.ticket)

        def stage(db, ticket, reply):
            db.execute("INSERT INTO staged_replies VALUES (?,?,?,?,?,?,?,?)", (*astuple(ticket), 26, "pass"))
            return "staged"

        def promote(db, ticket, reply, settle):
            db.execute("INSERT INTO settlements VALUES ('run-7',2,'probe-log',1,26,'ok','pass')")
            db.execute("INSERT INTO receipts SELECT * FROM staged_replies")
            db.execute("DELETE FROM staged_replies")
            db.execute("DELETE FROM intents")
            return "settled"

        policy = Policies(stage_reply=stage, fence_wakeup=fence, promote_staged=promote,
                          recover_reply=Mock(return_value=("retry", PROBE_RESULT)),
                          settle_evidence=Mock(), reconcile_commit=Mock())
        self.assertIn("结算一次", play(policy, "trace-stage-flow")[0])
        self.assertEqual(ticks, [35, 36])

    def test_promotion_serializes_recovery_and_rolls_back_cleanup_fault(self):
        readers, writes = set(), []

        def recover(db, ticket, reconcile):
            readers.add(get_ident())
            self.assertEqual(db.execute("SELECT kind FROM staged_replies").fetchone(), ("pass",))
            return reconcile(db, ticket, PROBE_RESULT), PROBE_RESULT

        def fence(db, lease, now, apply):
            return apply(db, lease.ticket) if leases(db) else "fenced"

        def settle(db, ticket, result):
            writes.append(result)
            db.execute("INSERT INTO settlements VALUES ('run-7',2,'probe-log',1,26,'ok','pass')")
            db.execute("DELETE FROM intents")
            return "settled"

        def script(db, ticket, reply, callback):
            self.assertEqual(callback(db, ticket, reply), "settled")
            db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)", (*astuple(PROBE_INTENT), 26, "pass"))
            db.execute("DELETE FROM staged_replies")
            return "settled"

        policy = Policies(recover_reply=recover, reconcile_commit=Mock(return_value="retry"),
                          fence_wakeup=fence, settle_evidence=settle, promote_staged=script)
        self.assertIn("仅一次", play(policy, "trace-promote-race")[0])
        self.assertEqual(len(readers), 2)
        self.assertEqual(writes, [PROBE_RESULT])
        self.assertIn("回滚", play(policy, "trace-promote-rollback")[0])
        self.assertEqual(writes, [PROBE_RESULT, PROBE_RESULT])

    def test_changed_staging_rejects_early_cleanup(self):
        def invalid(db, ticket, reply, settle):
            self.assertEqual(db.execute("SELECT kind FROM staged_replies").fetchone(), ("drop",))
            db.execute("DELETE FROM staged_replies")
            return "review"

        with self.assertRaisesRegex(ValueError, "保留原始状态"):
            play(Policies(promote_staged=invalid), "trace-promote-changed")

    def test_restart_demo_observes_three_durable_states(self):
        self.assertEqual(play(Policies(), "trace-restart-demo"), (
            "before-stage  登记 1，暂存 0，凭据 0",
            "during-commit  登记 1，暂存 1，凭据 0",
            "after-commit  登记 0，暂存 0，凭据 1"))

    def test_restart_staged_reuses_read_transaction(self):
        connections = []

        def recover(db, ticket, reconcile):
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            self.assertEqual(db.execute("SELECT * FROM staged_replies").fetchone(),
                             (*astuple(ticket), 26, "pass"))
            connections.append(db)
            return reconcile(db, ticket, PROBE_RESULT), PROBE_RESULT

        verify = Mock(return_value="retry")
        policy = Policies(recover_reply=recover, reconcile_commit=verify)
        self.assertEqual(play(policy, "trace-restart-staged")[-1], "重启决策 retry")
        verify.assert_called_once_with(connections[0], PROBE_INTENT, PROBE_RESULT)

    def test_restart_rejects_unverified_confirmation(self):
        policy = Policies(recover_reply=Mock(return_value=("confirmed", None)), reconcile_commit=Mock())
        with self.assertRaisesRegex(ValueError, "恢复状态"):
            play(policy, "trace-restart-saved")

    def test_restart_missing_needs_no_reconciliation(self):
        policy = Policies(recover_reply=Mock(return_value=("lookup", None)))
        self.assertEqual(play(policy, "trace-restart-missing")[-1], "重启决策 lookup")

    def test_finish_retries_original_receipt_after_transaction_rollback(self):
        ticks, replies = [], []

        def collect(active, mailbox, budget):
            self.assertEqual(len(active), 3)
            active.clear()
            return tuple(mailbox.get_nowait() for _ in range(3))

        def fence(db, lease, now, apply):
            ticks.append(now)
            return apply(db, lease.ticket)

        def settle(db, ticket, reply):
            replies.append(reply)
            db.execute("INSERT INTO settlements VALUES ('run-7',2,'probe-log',1,26,'ok','pass')")
            db.execute("DELETE FROM intents")
            return "settled"

        def script(pending, reports, commit):
            if len(pending) == 3:
                cancelled, failed = pending.popleft(), pending.popleft()
                self.assertTrue(cancelled.handle.future.cancelled())
                self.assertIsInstance(failed.handle.future.exception(), OSError)
                reports.extend([(cancelled.lease, "cancelled"), (failed.lease, "failed")])
                cancelled.handle.detach()
                failed.handle.detach()
            last, = pending
            status = commit(last.lease, last.handle.future.result())
            reports.append((last.lease, status))
            pending.popleft().handle.detach()

        policy = Policies(collect_queries=collect, fence_wakeup=fence, settle_evidence=settle, finish_queries=script)
        self.assertIn("回滚", play(policy, "trace-finish-rollback")[0])
        self.assertEqual(ticks, [36, 37])
        self.assertIs(replies[0], replies[1])
        self.assertIn("成功结算一次", play(policy, "trace-finish-flow")[-1])
        self.assertEqual(ticks, [36, 37, 36])
        self.assertIn("失去写权限", play(policy, "trace-finish-mixed")[0])

        def inspect(db, ticket, reply):
            self.assertTrue(db.in_transaction)
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            counts.append(tuple(db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                                for table in ("receipts", "settlements", "intents")))
            return next(verdicts)

        counts = []
        verdicts = iter(["confirmed", "retry", "review"])
        policy = Policies(collect_queries=collect, fence_wakeup=fence, settle_evidence=settle,
                          finish_queries=script, reconcile_commit=inspect)
        ticks.clear()
        self.assertIn("尝试写入 1 次", play(policy, "trace-ack-lost")[-1])
        self.assertEqual(ticks, [36])
        ticks.clear()
        self.assertIn("尝试写入 2 次", play(policy, "trace-ack-retry")[-1])
        self.assertEqual(ticks, [36, 37])
        self.assertIn("人工复核", play(policy, "trace-ack-legacy")[0])
        self.assertEqual(counts, [(1, 3, 0), (0, 2, 1), (0, 3, 0)])

    def test_ack_legacy_rejects_guessed_confirmation(self):
        with self.assertRaisesRegex(ValueError, "缺少调用凭据"):
            play(Policies(reconcile_commit=Mock(return_value="confirmed")), "trace-ack-legacy")

    def test_ack_inspection_cannot_end_read_transaction(self):
        def invalid(db, ticket, reply):
            db.commit()
            return "review"

        with self.assertRaisesRegex(ValueError, "事务快照"):
            play(Policies(reconcile_commit=invalid), "trace-ack-legacy")

    def test_finish_rejects_submission_of_cancelled_query(self):
        def wrong(pending, reports, commit):
            commit(pending[0].lease, None)

        with self.assertRaisesRegex(ValueError, "仅可提交"):
            play(Policies(finish_queries=wrong), "trace-finish-mixed")

    def test_collect_demo_shows_completion_order(self):
        self.assertIn("B、A", play(Policies(), "trace-collect-demo")[-1])

    def test_inbox_preserves_identity_for_already_finished_job(self):
        mailbox = CompletionInbox()
        lease = WakeLease(PROBE_INTENT, "甲", 1, 40)
        handle = QueryHandle(Future(), Mock(), Mock())
        handle.future.cancel()
        notify_on_done(mailbox, lease, handle)
        item = mailbox.get_nowait()
        self.assertIs(item.handle, handle)
        self.assertIs(item.lease, lease)
        self.assertTrue(mailbox.empty())
        with self.assertRaisesRegex(ValueError, "阻塞"):
            mailbox.get()

    def test_collect_rejects_stale_removal(self):
        def wrong(active, mailbox, budget):
            item = mailbox.get_nowait()
            self.assertIsNot(active.pop(item.lease), item.handle)
            return ()

        with self.assertRaisesRegex(ValueError, "原句柄"):
            play(Policies(collect_queries=wrong), "trace-collect-stale")

    def test_collect_worker_transfers_reverse_order(self):
        def dispatch(ready, active, now, budget, launch):
            a, b = ready
            active[a], active[b] = launch(a), launch(b)
            ready.clear()
            return "empty"

        def script(active, mailbox, budget):
            second, first = mailbox.get_nowait(), mailbox.get_nowait()
            self.assertEqual([x.lease.ticket.token for x in (second, first)], ["B", "A"])
            self.assertTrue(first.handle.future.done() and second.handle.future.done())
            active.clear()
            return second, first

        policy = Policies(dispatch_queries=dispatch, collect_queries=script)
        self.assertIn("B、A", play(policy, "trace-collect-flow")[0])

    def test_dispatch_budget_rejects_scanning_past_expired_prefix(self):
        def overrun(ready, active, now, budget, admit):
            self.assertEqual((now, budget), (35, 2))
            admit(ready[2])

        with self.assertRaisesRegex(ValueError, "过期项"):
            play(Policies(dispatch_queries=overrun), "trace-dispatch-budget")

    def test_dispatch_resumes_or_drops_expired_head(self):
        def scripted_admission(reserve, release, launch):
            if not reserve():
                return None
            handle = launch()

            def completed(job):
                self.assertEqual(job.result().ended, 26)
                release()

            handle.future.add_done_callback(completed)
            return handle

        def rounds(ready, active, now, budget, admit):
            self.assertEqual(budget, 3)
            if now == 35:
                self.assertEqual(ready.popleft().ticket.token, "B")
                key = ready.popleft()
                active[key] = admit(key)
                return "empty"
            key = ready.popleft()
            active[key] = admit(key)
            self.assertIsNone(admit(ready[0]))
            return "busy"

        policy = Policies(admit_query=scripted_admission, dispatch_queries=rounds)
        self.assertIn("从 B 继续", play(policy, "trace-dispatch-resume")[-1])
        self.assertIn("B 已到期", play(policy, "trace-dispatch-expire")[-1])

    def test_dispatch_refuses_lost_head(self):
        def drop(ready, active, now, budget, admit):
            key = ready.popleft()
            active[key] = admit(key)
            self.assertIsNone(admit(ready.popleft()))
            return "busy"

        def first_only(reserve, release, launch):
            return launch() if reserve() else None

        policy = Policies(admit_query=first_only, dispatch_queries=drop)
        with self.assertRaisesRegex(ValueError, "队首"):
            play(policy, "trace-dispatch-resume")

    def test_admit_demo_orders_detach_before_completion(self):
        lines = play(Policies(), "trace-admit-demo")
        self.assertIn("取消成功 False", lines[0])
        self.assertIn("36", lines[1])
        self.assertIn("40", lines[2])

    def test_admit_race_exposes_missing_return_on_failure(self):
        workers = set()

        def leak(reserve, release, launch):
            workers.add(get_ident())
            if reserve():
                return launch()

        with self.assertRaisesRegex(ValueError, "归还一次"):
            play(Policies(admit_query=leak), "trace-admit-race")
        self.assertEqual(len(workers), 2)

    def test_admit_scope_distinguishes_cancelled_from_running(self):
        def scope(start, watch):
            handle = start()
            handle.future.cancel()
            handle.detach()
            return "fenced"

        def premature(reserve, release, launch):
            self.assertTrue(reserve())
            handle = launch()
            release()
            return handle

        policy = Policies(admit_query=premature, scope_query=scope)
        with self.assertRaisesRegex(ValueError, "提前归还"):
            play(policy, "trace-admit-running")
        with self.assertRaisesRegex(ValueError, "归还一次"):
            play(policy, "trace-admit-queued")

        def queued(reserve, release, launch):
            self.assertTrue(reserve())
            handle = launch()
            self.assertFalse(handle.future.running())
            handle.future.add_done_callback(lambda job: release() if job.cancelled() else None)
            return handle

        policy = Policies(admit_query=queued, scope_query=scope)
        self.assertIn("已可复用", play(policy, "trace-admit-queued")[-1])

    def test_scope_demo_compares_real_future_states(self):
        lines = play(Policies(), "trace-scope-demo")
        self.assertIn("True", lines[0])
        self.assertIn("False", lines[1])

    def test_scope_cancel_race_after_lost_heartbeat(self):
        def watch(lease, start, period, wait, renew, commit):
            self.assertIsNone(wait(35))
            self.assertIsNone(renew(lease, 35))
            return "fenced"

        def script(start, run):
            handle = start()
            self.assertEqual(run(handle.wait_until), "fenced")
            self.assertFalse(handle.future.done())
            handle.future.cancel()
            handle.detach()
            return "fenced"

        policy = Policies(scope_query=script, watch_wakeup=watch)
        self.assertEqual(play(policy, "trace-scope-queued")[-1], "退出 fenced")
        self.assertIn("迟到回执未结算", play(policy, "trace-scope-running")[-1])

    def test_scope_completed_at_expiry_requires_detach(self):
        def watch(lease, start, period, wait, renew, commit):
            self.assertEqual(wait(35).at, lease.expires)
            return "expired"

        def script(start, run):
            handle = start()
            result = run(handle.wait_until)
            self.assertTrue(handle.future.done())
            handle.detach()
            return result

        policy = Policies(scope_query=script, watch_wakeup=watch)
        self.assertEqual(play(policy, "trace-scope-expired")[-1], "退出 expired")
        leak = Policies(scope_query=lambda start, run: run(start().wait_until), watch_wakeup=watch)
        with self.assertRaisesRegex(ValueError, "释放顺序"):
            play(leak, "trace-scope-expired")

    def test_scope_rejects_error_converted_to_status(self):
        def watch(lease, start, period, wait, renew, commit):
            wait(35)

        def swallow(start, run):
            with self.assertRaises(OSError):
                run(start().wait_until)
            return "断线"

        with self.assertRaisesRegex(ValueError, "异常被吞掉"):
            play(Policies(scope_query=swallow, watch_wakeup=watch), "trace-scope-error")

    def test_watch_script_uses_receipt_time_and_latest_lease(self):
        def renew(db, lease, now, ttl, cap, guard):
            def write(conn, ticket):
                conn.execute("UPDATE wake_leases SET expires=40")
                return "renewed"

            guard(db, lease, now, write)
            return WakeLease(PROBE_INTENT, "甲", 1, 40)

        def settle(db, ticket, reply):
            self.assertEqual(reply.ended, 26)
            db.execute("INSERT INTO settlements VALUES ('run-7',2,'probe-log',1,26,'ok','pass')")
            db.execute("DELETE FROM intents")
            return "settled"

        def script(lease, start, period, wait, beat, commit):
            self.assertEqual((start, period), (32, 3))
            self.assertIsNone(wait(35))
            fresh = beat(lease, 35)
            event = wait(38)
            return commit(fresh, 38, event.reply)

        fence = Mock(side_effect=lambda db, lease, now, apply: apply(db, lease.ticket))
        policy = Policies(watch_wakeup=script, renew_wakeup=renew, fence_wakeup=fence, settle_evidence=settle)
        self.assertEqual(play(policy, "trace-watch-flow")[-1], "本轮结束 settled")
        self.assertEqual([c.args[2] for c in fence.call_args_list], [35, 38])

    def test_watch_reschedule_blocks_heartbeat(self):
        def renew(db, lease, now, ttl, cap, guard):
            self.assertEqual(db.execute("SELECT resume_at FROM wakeups").fetchone(), (42,))
            self.assertEqual(guard(db, lease, now, None), "fenced")

        def script(lease, start, period, wait, beat, commit):
            self.assertIsNone(wait(35))
            self.assertIsNone(beat(lease, 35))
            return "fenced"

        policy = Policies(watch_wakeup=script, renew_wakeup=renew, fence_wakeup=Mock(return_value="fenced"),
                          settle_evidence=Mock(side_effect=AssertionError))
        self.assertEqual(play(policy, "trace-watch-lost")[-1], "本轮结束 fenced")

    def test_watch_cannot_skip_first_heartbeat(self):
        def script(lease, start, period, wait, beat, commit):
            wait(37)

        policy = Policies(watch_wakeup=script, renew_wakeup=Mock(), fence_wakeup=Mock(), settle_evidence=Mock())
        with self.assertRaisesRegex(ValueError, "等待窗口"):
            play(policy, "trace-watch-expired")

    def test_renewal_exercise_fixture_reaches_student_hook(self):
        from unittest.mock import patch
        from . import lab314_renew_wakeup

        with patch.object(lab314_renew_wakeup, "solve", side_effect=NotImplementedError("fixture ready")):
            with self.assertRaisesRegex(NotImplementedError, "fixture ready"):
                lab314_renew_wakeup.check()

    def test_renewal_race_serializes_same_snapshot(self):
        workers = set()

        def fence(db, lease, now, apply):
            workers.add(get_ident())
            return apply(db, lease.ticket) if leases(db)[0][-1] == 37 else "fenced"

        def renew(db, lease, now, ttl, cap, guard):
            def write(conn, ticket):
                conn.execute("UPDATE wake_leases SET expires=41")
                return "renewed"

            if guard(db, lease, now, write) == "renewed":
                return WakeLease(PROBE_INTENT, "甲", 1, 41)

        lines = play(Policies(renew_wakeup=renew, fence_wakeup=fence), "trace-renew-race")
        self.assertEqual(len(workers), 2)
        self.assertIn("快照过期", lines[0])

    def test_expired_heartbeat_loses_to_takeover(self):
        def take(db, worker, now, ttl):
            db.execute("UPDATE wake_leases SET worker='乙', generation=2, expires=42")
            return WakeLease(PROBE_INTENT, worker, 2, 42)

        def renew(db, lease, now, ttl, cap, fence):
            self.assertEqual(now, lease.expires)
            self.assertEqual(fence(db, lease, now, None), "fenced")

        policy = Policies(lease_wakeup=take, fence_wakeup=Mock(return_value="fenced"), renew_wakeup=renew)
        self.assertIn("第 2 代", play(policy, "trace-renew-takeover")[0])

    def test_renewed_snapshot_required_for_final_write(self):
        checks = []

        def fence(db, lease, now, apply):
            checks.append((now, lease.expires))
            if now == 36 and lease.expires == 37:
                return "fenced"
            return apply(db, lease.ticket)

        def renew(db, lease, now, ttl, cap, guard):
            def script(conn, ticket):
                if now == 35:
                    conn.execute("UPDATE wake_leases SET expires=41")
                    return "renewed"
                return "kept"

            guard(db, lease, now, script)
            return WakeLease(PROBE_INTENT, "甲", 1, 41)

        def settle(db, ticket, reply):
            db.execute("INSERT INTO settlements VALUES ('run-7',2,'probe-log',1,26,'ok','pass')")
            db.execute("DELETE FROM intents")
            return "settled"

        policy = Policies(fence_wakeup=fence, renew_wakeup=renew, settle_evidence=settle)
        self.assertIn("结算成功", play(policy, "trace-renew-flow")[-1])
        self.assertEqual(checks, [(35, 37), (36, 41), (36, 37), (40, 41)])

    def test_same_name_takeover_allows_only_one_settlement(self):
        generations = iter((1, 2))
        seen = []

        def acquire(db, worker, now, ttl):
            generation = next(generations)
            db.execute("INSERT OR REPLACE INTO wake_leases VALUES ('run-7','p-1',?,?,?)",
                       (worker, generation, now + ttl))
            return WakeLease(PROBE_INTENT, worker, generation, now + ttl)

        def script(db, lease, now, apply):
            seen.append((lease.generation, now))
            if now == 39:
                return apply(db, lease.ticket)
            return "fenced"

        def settle(db, ticket, reply):
            self.assertTrue(db.in_transaction)
            self.assertEqual(leases(db), (("run-7", "p-1", "甲", 2, 42),))
            db.execute("INSERT INTO settlements VALUES ('run-7',2,'probe-log',1,26,'ok','pass')")
            db.execute("DELETE FROM intents")
            return "settled"

        hook = Mock(side_effect=settle)
        policy = Policies(lease_wakeup=acquire, fence_wakeup=script, settle_evidence=hook)
        lines = play(policy, "trace-fence-flow")
        self.assertEqual(seen, [(1, 38), (2, 39), (2, 40)])
        self.assertIn("结算成功", lines[1])
        hook.assert_called_once()

    def test_rejected_worker_cannot_call_writer(self):
        def unchecked(db, lease, now, apply):
            return apply(db, lease.ticket)

        for suffix in ("expire", "generation", "delay"):
            with self.assertRaisesRegex(ValueError, "越权"):
                play(Policies(fence_wakeup=unchecked), "trace-fence-" + suffix)

    def test_failed_writer_rolls_back_trigger_cleanup(self):
        def fail(db, ticket):
            db.execute("DELETE FROM intents")
            raise sqlite3.IntegrityError("故障")

        with inbox() as path, closing(sqlite3.connect(path)) as db:
            with db:
                create_journal(db)
                create_intents(db)
                create_wakeups(db)
                create_leases(db)
                db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(PROBE_INTENT))
                db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
                db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1','甲',1,37)")
            lease = WakeLease(PROBE_INTENT, "甲", 1, 37)
            with self.assertRaisesRegex(sqlite3.IntegrityError, "故障"):
                guarded_commit(path, lambda conn, l, now, apply: apply(conn, l.ticket),
                               lease, 35, fail, "settled")
            self.assertEqual(leases(db), (("run-7", "p-1", "甲", 1, 37),))
            self.assertEqual(wakeups(db), (("run-7", "p-1", 32),))
            self.assertEqual(db.execute("SELECT * FROM intents").fetchone(), astuple(PROBE_INTENT))

    def test_two_connections_observe_one_committed_lease(self):
        workers = set()

        def race(db, worker, now, ttl):
            self.assertTrue(db.in_transaction)
            workers.add(get_ident())
            if len(workers) == 1:
                db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1',?,1,37)", (worker,))
                return WakeLease(PROBE_INTENT, worker, 1, 37)
            self.assertEqual(len(leases(db)), 1)
            self.assertNotEqual(leases(db)[0][2], worker)
            return None

        lines = play(Policies(lease_wakeup=race), "trace-lease-race")
        self.assertEqual(len(workers), 2)
        self.assertIn("另一位未领取", lines[0])

    def test_defer_does_not_reset_generation(self):
        def postpone(db, ticket, result):
            db.execute("UPDATE wakeups SET resume_at=40")
            return "saved"

        seen = []

        def steps(db, worker, now, ttl):
            seen.append(now)
            if now == 32:
                db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1','甲',1,37)")
                return WakeLease(PROBE_INTENT, worker, 1, 37)
            self.assertEqual(leases(db), (("run-7", "p-1", "甲", 1, 37),))
            if now >= 37:
                self.assertEqual(wakeups(db)[0][2], 40)
            if now == 40:
                db.execute("UPDATE wake_leases SET worker='乙', generation=2, expires=45")
                return WakeLease(PROBE_INTENT, worker, 2, 45)
            return None

        lines = play(Policies(lease_wakeup=steps, defer_evidence=postpone), "trace-lease-flow")
        self.assertEqual(seen, [32, 36, 37, 40])
        self.assertIn("第 40 刻", lines[-1])

    def test_rejects_inconsistent_lease_and_cleans_up_on_settlement(self):
        def overwrite(db, *args):
            db.execute("DELETE FROM wakeups")

        with inbox() as path, closing(sqlite3.connect(path)) as db:
            with db:
                create_journal(db)
                create_intents(db)
                create_wakeups(db)
                create_leases(db)
                db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(PROBE_INTENT))
                db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
            for take in (overwrite, Mock(return_value=WakeLease(PROBE_INTENT, "甲", 1, 37))):
                with self.assertRaises(ValueError):
                    take_once(path, take, "甲", 32, 5)
                self.assertEqual(wakeups(db), (("run-7", "p-1", 32),))
                self.assertEqual(leases(db), ())
            with db:
                db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1','甲',1,37)")
                db.execute("DELETE FROM intents")
            self.assertEqual((leases(db), wakeups(db)), ((), ()))
