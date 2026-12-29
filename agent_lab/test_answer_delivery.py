import sqlite3
import unittest
import json
from contextlib import closing
from threading import get_ident
from unittest.mock import Mock

from .answer_delivery import (AnswerSignal, GenerationLease, audience_scene, display_scene, fill_scene, initialize,
                              leader_scene, notify_scene, publish, read_view, refresh_scene, seal_scene, serve_scene)
from .page_inbox import inbox
from .runtime import Policies


class AnswerDeliveryTests(unittest.TestCase):
    def test_signal_preserves_early_broadcast_for_multiple_readers(self):
        signal = AnswerSignal()
        seen = signal.revision()
        self.assertFalse(signal.wait_after(seen, 0))
        signal.notify()
        signal.notify()
        self.assertTrue(signal.wait_after(seen, 0))
        self.assertTrue(signal.wait_after(seen, 0))
        self.assertEqual(signal.revision(), seen + 2)
        self.assertFalse(signal.wait_after(signal.revision(), 0))

    def test_notify_scene_rejects_late_subscription(self):
        def late(budget, revision, probe, wait):
            probe()
            wait(revision())

        with self.assertRaisesRegex(ValueError, "查询前"):
            notify_scene(Policies(await_answer=late), "trace-notify-gap")

    def test_notify_two_probe_script_checks_permissions_after_waking(self):
        def script(budget, revision, probe, wait):
            self.assertEqual(budget, 2)
            self.assertEqual(revision(), 0)
            self.assertEqual(probe(), ("pending", None))
            self.assertTrue(wait(0))
            self.assertEqual(revision(), 1)
            return probe()

        def serve(claim, generate, seal, read):
            if claim() == "wait":
                return "pending", None
            result = read()
            return ("answered", result) if result else ("unavailable", None)

        policy = Policies(await_answer=script, serve_answer=serve)
        for case, status in (("gap", "answered"), ("noise", "pending"),
                             ("revoke", "unavailable"), ("flow", "answered")):
            self.assertIn(status, notify_scene(policy, "trace-notify-" + case)[-1])

    def test_serve_rejects_exposing_drafts_after_conflict(self):
        def unsafe(claim, generate, seal, read):
            token = claim()
            draft = generate(token)
            seal(token, draft)
            return "answered", draft

        with self.assertRaisesRegex(ValueError, "短路"):
            serve_scene(Policies(serve_answer=unsafe), "trace-serve-conflict")

    def test_serve_committed_answer_needs_fresh_read(self):
        checks = []

        def claim(db, who, epoch, version, worker, now, ttl):
            if now == 14:
                return "ready"
            db.execute("INSERT INTO answer_generations VALUES ('北','甲','T7',3,7,'A',1,15)")
            return GenerationLease("A", 1, 15)

        def fill(db, who, epoch, version, draft):
            db.execute("INSERT INTO answer_index VALUES (55,'北','甲','T7',3,7)")
            db.execute("INSERT INTO answer_payloads VALUES (55,'supported','[42, 71]')")
            return "stored"

        def seal(db, token, now, answer, write):
            db.execute("UPDATE answer_generations SET expires=12")
            return write(db, token.who, 3, 7, answer)

        def read(db, who, epoch, version, load):
            self.assertTrue(db.in_transaction)
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            enabled, = db.execute("SELECT enabled FROM answer_grants").fetchone()
            checks.append(enabled)
            return load(55) if enabled else None

        def script(acquire, generate, commit, reopen):
            token = acquire()
            if token != "ready":
                self.assertEqual(commit(token, generate(token)), "stored")
            answer = reopen()
            return ("answered", answer) if answer else ("unavailable", None)

        policy = Policies(claim_generation=claim, fill_answer=fill, seal_generation=seal,
                          audience_answer=read, serve_answer=script)
        self.assertIn("只生成一次", serve_scene(policy, "trace-serve-flow")[-1])
        self.assertIn("未向页面", serve_scene(policy, "trace-serve-revoke")[-1])
        self.assertEqual(checks, [1, 1, 0])

    def test_seal_same_worker_race_and_transaction_fault(self):
        workers, writes = set(), []

        def take(db, who, epoch, version, worker, now, ttl):
            db.execute("UPDATE answer_generations SET generation=2, expires=20")
            return GenerationLease("A", 2, 20)

        def write(db, who, epoch, version, verdict):
            writes.append(verdict)
            db.execute("INSERT INTO answer_index VALUES (23,'北','甲','T7',3,7)")
            db.execute("INSERT INTO answer_payloads VALUES (23,'symptom','[8]')")
            return "stored"

        def script(db, claim, now, verdict, fill):
            workers.add(get_ident())
            if claim.lease.generation == 1:
                return "fenced"
            self.assertEqual(fill(db, claim.who, 3, 7, verdict), "stored")
            db.execute("UPDATE answer_generations SET expires=16")
            return "stored"

        policy = Policies(claim_generation=take, fill_answer=write, seal_generation=script)
        self.assertIn("第 2 代", seal_scene(policy, "trace-seal-race")[0])
        self.assertEqual(len(workers), 2)
        self.assertIn("回滚", seal_scene(policy, "trace-seal-rollback")[0])
        self.assertEqual(writes, [("symptom", (8,)), ("symptom", (8,))])

    def test_seal_denies_callback_after_regrant(self):
        def wrong(db, claim, now, verdict, fill):
            return fill(db, claim.who, 3, 7, verdict)

        with self.assertRaisesRegex(ValueError, "失效"):
            seal_scene(Policies(seal_generation=wrong), "trace-seal-stale")

    def test_seal_duplicate_retires_claim(self):
        def script(db, claim, now, verdict, fill):
            if db.execute("SELECT expires FROM answer_generations").fetchone() == (16,):
                return "fenced"
            outcome = fill(db, claim.who, 3, 7, verdict)
            db.execute("UPDATE answer_generations SET expires=16")
            return outcome

        self.assertIn("拒绝重放", seal_scene(Policies(seal_generation=script), "trace-seal-replay")[0])

    def test_leader_splits_only_distinct_readers(self):
        for scenario in ("race", "split"):
            threads = set()

            def claim(db, who, epoch, version, worker, now, ttl):
                threads.add(get_ident())
                if scenario == "race" and len(threads) == 2:
                    return "wait"
                db.execute("INSERT INTO answer_generations VALUES ('北',?,'T7',3,7,?,1,15)", (who.viewer, worker))
                return GenerationLease(worker, 1, 15)

            lines = leader_scene(Policies(claim_generation=claim), "trace-leader-" + scenario)
            self.assertEqual(len(threads), 2)
            self.assertIn("等待" if scenario == "race" else "分别", lines[0])

    def test_leader_rejects_reused_generation(self):
        def broken(db, who, epoch, version, worker, now, ttl):
            if now == 14:
                return "wait"
            db.execute("INSERT OR REPLACE INTO answer_generations VALUES ('北','甲','T7',3,7,'A',1,?)", (now + ttl,))
            return GenerationLease("A", 1, now + ttl)

        with self.assertRaisesRegex(ValueError, "更换代次"):
            leader_scene(Policies(claim_generation=broken), "trace-leader-expiry")

    def test_leader_sees_cache_and_later_revocation(self):
        seen = []

        def claim(db, who, epoch, version, worker, now, ttl):
            seen.append((db.execute("SELECT enabled FROM answer_grants WHERE viewer='甲'").fetchone()[0],
                         db.execute("SELECT COUNT(*) FROM answer_payloads").fetchone()[0]))
            if now == 10:
                db.execute("INSERT INTO answer_generations VALUES ('北','甲','T7',3,7,'A',1,15)")
                return GenerationLease("A", 1, 15)
            return {12: "ready", 13: "stale"}[now]

        def fill(db, who, epoch, version, draft):
            db.execute("INSERT INTO answer_index VALUES (12,'北','甲','T7',3,7)")
            db.execute("INSERT INTO answer_payloads VALUES (12,'symptom','[8]')")
            return "stored"

        leader_scene(Policies(claim_generation=claim, fill_answer=fill), "trace-leader-flow")
        self.assertEqual(seen, [(1, 0), (1, 1), (0, 1)])

    def test_fill_serializes_race_and_replays_winner(self):
        workers, drafts = set(), []
        script = iter(["stored", "conflict", "duplicate"])

        def fill(db, who, epoch, version, verdict):
            status = next(script)
            if status != "duplicate":
                workers.add(get_ident())
            drafts.append(verdict)
            if status == "stored":
                db.execute("INSERT INTO answer_index VALUES (81,'北','甲','T7',3,7)")
                db.execute("INSERT INTO answer_payloads VALUES (81,?,?)", (verdict[0], json.dumps(verdict[1])))
            return status

        self.assertIn("一人成功", fill_scene(Policies(fill_answer=fill), "trace-fill-race")[0])
        self.assertEqual(len(workers), 2)
        self.assertNotEqual(drafts[0], drafts[1])
        self.assertEqual(drafts[0], drafts[2])

    def test_fill_rollback_and_reopen(self):
        def write(db, who, epoch, version, verdict):
            db.execute("INSERT INTO answer_index VALUES (93,'北','甲','T7',3,7)")
            db.execute("INSERT INTO answer_payloads VALUES (93,'supported','[42, 71]')")
            return "stored"

        def read(db, who, epoch, version, open_entry):
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            return open_entry(93)

        policy = Policies(fill_answer=write, audience_answer=read)
        self.assertIn("同步回滚", fill_scene(policy, "trace-fill-rollback")[0])
        self.assertIn("重连", fill_scene(policy, "trace-fill-flow")[0])

    def test_fill_regrant_changes_only_epoch(self):
        def stale(db, who, epoch, version, verdict):
            self.assertEqual((epoch, version), (3, 7))
            self.assertEqual(db.execute("SELECT epoch,version,enabled FROM answer_grants").fetchone(), (4, 7, 1))
            return "stale"

        self.assertIn("被拒绝", fill_scene(Policies(fill_answer=stale), "trace-fill-regrant")[0])

    def test_audience_refuses_wrong_entry_before_open(self):
        def leak(db, who, epoch, version, open_entry):
            return open_entry(91)

        with self.assertRaisesRegex(ValueError, "禁止打开"):
            audience_scene(Policies(audience_answer=leak), "trace-audience-split")

    def test_audience_regrant_keeps_old_rows_inaccessible(self):
        states = []

        def script(db, who, epoch, version, open_entry):
            self.assertTrue(db.in_transaction)
            state = db.execute("SELECT enabled, epoch FROM answer_grants WHERE tenant='北' AND viewer='乙' AND ticket='T7'").fetchone()
            count = db.execute("SELECT COUNT(*) FROM answer_index").fetchone()[0]
            states.append((epoch, *state, count))
            if len(states) == 4:
                return open_entry(99)

        lines = audience_scene(Policies(audience_answer=script), "trace-audience-regrant")
        self.assertEqual(states, [(3, 0, 3, 4), (3, 1, 4, 4), (4, 1, 4, 4), (4, 1, 4, 5)])
        self.assertIn("才恢复读取", lines[0])

    def test_audience_flow_uses_distinct_visible_findings(self):
        def script(db, who, epoch, version, open_entry):
            self.assertEqual((epoch, version), (3, 7))
            return open_entry({"甲": 37, "乙": 86}[who.viewer])

        remap = Mock(side_effect=[("supported", (42, 71)), ("symptom", (8,))])
        policy = Policies(audience_answer=script, remap_verdict=remap, weigh_reports=Mock())
        lines = audience_scene(policy, "trace-audience-flow")
        self.assertNotEqual(lines[0].split()[-1], lines[1].split()[-1])
        a, b = [item.args[1] for item in remap.call_args_list]
        self.assertEqual(a[0], b[0])
        self.assertEqual([item[1].kind for item in a], ["timeout", "rule", "drop"])
        self.assertEqual(b[1:], ((71, None), (42, None)))

    def test_display_demo_exposes_version_gap(self):
        self.assertIn("版本 7，当前证据版本 8", display_scene(Policies(), "trace-display-demo")[0])

    def test_display_blocks_history_and_invalid_storage(self):
        def fallback(db, view, verify):
            self.assertEqual(view.version, 8)
            self.assertEqual(db.execute("SELECT MIN(version) FROM answers").fetchone(), (7,))
            return "supported", (42, 71)

        with self.assertRaisesRegex(ValueError, "不得展示"):
            display_scene(Policies(display_answer=fallback), "trace-display-revoke")

        def premature(db, view, verify):
            self.assertEqual(db.execute("SELECT refs FROM answers WHERE version=8").fetchone(), ("[8.0]",))
            verify(view)

        with self.assertRaisesRegex(ValueError, "重算次数"):
            display_scene(Policies(display_answer=premature), "trace-display-invalid")

    def test_display_rechecks_semantics(self):
        def inspect(db, view, verify):
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            self.assertEqual(verify(view), ("symptom", (8,)))
            self.assertEqual(db.execute("SELECT label FROM answers WHERE version=8").fetchone(), ("insufficient",))

        lines = display_scene(Policies(display_answer=inspect), "trace-display-drift")
        self.assertIn("未回退", lines[0])

    def test_display_flow_checks_three_separate_reads(self):
        seen = []

        def inspect(db, view, verify):
            seen.append((view.version, db.execute("SELECT COUNT(*) FROM answers").fetchone()[0]))
            if len(seen) == 2:
                return verify(view)

        def refresh(budget, read, draft, submit):
            current = read()
            self.assertTrue(submit(8, draft(current)))
            return "published"

        remap = Mock(return_value=("symptom", (8,)))
        policy = Policies(display_answer=inspect, refresh_answer=refresh, remap_verdict=remap, weigh_reports=Mock())
        lines = display_scene(policy, "trace-display-flow")
        self.assertEqual(seen, [(8, 1), (8, 2), (9, 2)])
        self.assertEqual(remap.call_count, 2)
        self.assertEqual(lines[2], "引用 #8")

    def test_revoke_and_restore_invalidates_even_identical_view(self):
        with inbox() as path:
            initialize(path)
            old = read_view(path)
            with closing(sqlite3.connect(path)) as db, db:
                for allowed in (0, 1):
                    db.execute("UPDATE visibility SET allowed=? WHERE number=42", (allowed,))
            new = read_view(path)
            self.assertEqual(old.slots, new.slots)
            self.assertEqual(new.version, old.version + 2)
            self.assertFalse(publish(path, old.version, ("supported", (42, 71))))
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(list(db.execute("SELECT * FROM answers")), [])

    def test_refresh_rejects_relabelled_old_draft(self):
        def invalid(budget, read, draft, submit):
            old = read()
            verdict = draft(old)
            self.assertFalse(submit(old.version, verdict))
            current = read()
            draft(current)
            submit(current.version, verdict)

        with self.assertRaisesRegex(ValueError, "同一版本"):
            refresh_scene(Policies(refresh_answer=invalid), "trace-refresh-revoke")

    def test_scripted_two_rounds(self):
        for case, expected in (("revoke", "#8"), ("churn", "暂缓展示"), ("flow", "#42、#63")):
            def script(budget, read, draft, submit):
                self.assertEqual(budget, 2)
                old = read()
                self.assertFalse(submit(7, draft(old)))
                current = read()
                self.assertEqual(current.version, 8)
                self.assertNotEqual(old.slots, current.slots)
                self.assertEqual(submit(8, draft(current)), case != "churn")
                return "deferred" if case == "churn" else "published"

            remap = Mock(side_effect=[("supported", (42, 71)), ("conflict", (42, 63))])
            policy = Policies(refresh_answer=script, remap_verdict=remap, weigh_reports=Mock())
            lines = refresh_scene(policy, "trace-refresh-" + case)
            self.assertIn(expected, lines[-1])
            if case == "flow":
                before, after = [entry.args[1] for entry in remap.call_args_list]
                self.assertEqual(before[:3], after[:3])
                self.assertIsNone(before[-1][1])
                self.assertEqual(after[-1][1].kind, "pass")
