import sqlite3
import unittest
from contextlib import closing
from dataclasses import astuple
from threading import get_ident
from unittest.mock import Mock

from .evidence_journal import PROBE_INTENT, ResumeState, claim_once, create_intents, intents, play, seed
from .page_inbox import inbox
from .report_verdict import MIRROR, PROBE, Schedule
from .runtime import Policies


class EvidenceJournalTests(unittest.TestCase):
    def test_wakeup_cleanup_follows_intent_transaction(self):
        from .evidence_journal import create_wakeups, due, wakeups

        with inbox() as path, closing(sqlite3.connect(path)) as db:
            with db:
                create_intents(db)
                create_wakeups(db)
                db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(PROBE_INTENT))
                db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
                db.execute("INSERT INTO wakeups VALUES ('other','p-1',31)")
            self.assertEqual(due(path, 31), ())
            self.assertEqual(due(path, 32), (PROBE_INTENT,))
            db.execute("DELETE FROM intents")
            self.assertEqual(wakeups(db), (("other", "p-1", 31),))
            db.rollback()
            self.assertEqual(due(path, 32), (PROBE_INTENT,))
            with db:
                db.execute("DELETE FROM intents")
            self.assertEqual(due(path, 100), ())
            self.assertEqual(wakeups(db), (("other", "p-1", 31),))

    def test_concurrent_wakeup_fixture_keeps_later_time(self):
        workers = set()

        def fixture(db, ticket, result):
            self.assertTrue(db.in_transaction)
            workers.add(get_ident())
            if len(workers) == 1:
                db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',?)", (result.resume_at,))
                return "saved"
            if result.resume_at == 32:
                return "kept"
            db.execute("UPDATE wakeups SET resume_at=39")
            return "saved"

        lines = play(Policies(defer_evidence=fixture), "trace-wake-race")
        self.assertEqual(len(workers), 2)
        self.assertIn("第 39 刻可查", lines[-1])

    def test_reopened_wakeup_flow_cannot_resurrect_completed_job(self):
        from .evidence_journal import PollResult

        def once(ticket, start, deadline, limit, current, poll):
            self.assertEqual(current(), ticket)
            status, hint = poll(ticket, start)
            if start == 27:
                self.assertEqual((status, hint), ("unknown", 32))
                return PollResult("limit", (27,), 32)
            return PollResult(status, (start,))

        def defer(db, ticket, result):
            if result.resume_at == 32:
                db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
                return "saved"
            self.assertEqual(intents(db), ())
            return "stale"

        def settle(db, ticket, reply):
            if reply is None:
                return "unknown"
            return self.probe_fixture(db, ticket, reply)

        policy = Policies(defer_evidence=defer, poll_evidence=once, settle_evidence=settle)
        self.assertIn("迟到写入得到 stale", play(policy, "trace-wake-flow")[-1])

    def test_poll_distinguishes_peer_before_and_during_lookup(self):
        from .evidence_journal import PollResult

        for case in ("peer", "race"):
            steps = iter(("unknown", "settled", "stale"))

            def settle(db, ticket, reply):
                action = next(steps)
                if action == "settled":
                    return self.probe_fixture(db, ticket, reply)
                if action == "stale":
                    self.assertFalse(intents(db))
                return action

            def replay(ticket, start, deadline, limit, current, poll):
                self.assertEqual(current(), ticket)
                self.assertEqual(poll(ticket, 27), ("unknown", 32))
                if case == "peer":
                    self.assertIsNone(current())
                    return PollResult("reload", (27,))
                self.assertEqual(current(), ticket)
                self.assertEqual(poll(ticket, 32), ("stale", None))
                return PollResult("reload", (27, 32))

            lines = play(Policies(poll_evidence=replay, settle_evidence=settle), "trace-poll-" + case)
            self.assertIn("reload", lines[-1])
            self.assertEqual(sum("刻核对" in line for line in lines), 1 if case == "peer" else 2)

    def test_delayed_receipt_is_settled_once(self):
        from .evidence_journal import PollResult, PROBE_RESULT

        def settle(db, ticket, reply):
            if reply is None:
                return "unknown"
            self.assertEqual(reply, PROBE_RESULT)
            return self.probe_fixture(db, ticket, reply)

        def script(ticket, start, deadline, limit, current, poll):
            for at, expected in ((27, ("unknown", 32)), (32, ("unknown", None)), (34, ("settled", None))):
                self.assertEqual(current(), ticket)
                self.assertEqual(poll(ticket, at), expected)
            return PollResult("settled", (27, 32, 34))

        lines = play(Policies(poll_evidence=script, settle_evidence=settle), "trace-poll-later")
        self.assertIn("settled", lines[-1])

    def test_poll_pause_keeps_intent_and_resume_time(self):
        from .evidence_journal import PollResult

        for case, times, next_at in (("limit", (27, 32), 34), ("deadline", (27,), 32)):
            def pause(ticket, start, deadline, limit, current, poll):
                for at in times:
                    self.assertEqual(current(), ticket)
                    self.assertEqual(poll(ticket, at)[0], "unknown")
                return PollResult(case, times, next_at)

            policy = Policies(poll_evidence=pause, settle_evidence=Mock(return_value="unknown"))
            self.assertIn(f"第 {next_at} 刻继续", play(policy, "trace-poll-" + case)[-1])

    @staticmethod
    def probe_fixture(db, ticket, reply):
        db.execute("INSERT INTO settlements VALUES ('run-7',2,'probe-log',1,26,'ok','pass')")
        db.execute("DELETE FROM intents WHERE run_id='run-7'")
        return "settled"

    def test_settlement_race_and_transaction_failure(self):
        workers = set()

        def race(db, ticket, reply):
            self.assertTrue(db.in_transaction)
            workers.add(get_ident())
            if len(workers) == 1:
                return self.probe_fixture(db, ticket, reply)
            self.assertEqual(intents(db), ())
            self.assertEqual(db.execute("SELECT count(*) FROM settlements WHERE run_id='run-7'").fetchone(), (2,))
            return "stale"

        lines = play(Policies(settle_evidence=race), "trace-settle-race")
        self.assertEqual(len(workers), 2)
        self.assertIn("只有一方", lines[0])
        lines = play(Policies(settle_evidence=self.probe_fixture), "trace-settle-fault")
        self.assertIn("回滚", lines[0])

    def test_unknown_then_confirmed_then_duplicate_before_replay(self):
        from dataclasses import replace
        from .evidence_journal import PROBE_RESULT

        def claim(db, ticket):
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(ticket))
            return "claimed"

        seen = []

        def script(db, ticket, reply):
            seen.append(reply)
            if len(seen) == 1:
                return "unknown"
            if len(seen) == 2:
                return self.probe_fixture(db, ticket, reply)
            return "stale"

        def replay(db, run, trace, facts, options, budget, start):
            self.assertEqual(intents(db), ())
            self.assertEqual(db.execute("SELECT tries, kind FROM settlements WHERE run_id=? AND seq=2",
                                        (run,)).fetchone(), (1, "pass"))
            return ResumeState((*facts, MIRROR.target, replace(PROBE.target, kind="pass")),
                               (), (MIRROR.name, PROBE.name), 0, 26)

        policy = Policies(claim_evidence=claim, settle_evidence=script, replay_evidence=replay)
        self.assertIn("余额 0", play(policy, "trace-settle-flow")[-1])
        self.assertEqual(seen, [None, PROBE_RESULT, PROBE_RESULT])

    def test_incomplete_settlement_is_rolled_back(self):
        from .evidence_journal import PROBE_RESULT, settle_once

        def partial(db, ticket, reply):
            db.execute("DELETE FROM intents")
            return "settled"

        with inbox() as path, closing(sqlite3.connect(path)) as db:
            seed(path, "trace-settle-repeat")
            with db:
                create_intents(db)
                db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(PROBE_INTENT))
            with self.assertRaisesRegex(ValueError, "一起变更"):
                settle_once(path, partial, PROBE_INTENT, lambda *_: PROBE_RESULT)
            self.assertEqual(intents(db), (astuple(PROBE_INTENT),))

    def test_claim_race_observes_committed_winner(self):
        workers = set()

        def compete(db, intent):
            self.assertTrue(db.in_transaction)
            workers.add(get_ident())
            if len(workers) == 1:
                db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(intent))
                return "claimed"
            self.assertEqual(len(intents(db)), 1)
            self.assertNotEqual(intents(db)[0][2], intent.token)
            return "busy"

        lines = play(Policies(claim_evidence=compete), "trace-claim-race")
        self.assertEqual(len(workers), 2)
        self.assertIn("未结算登记 1 条", lines[-1])

    def test_pending_intent_does_not_reduce_settled_balance(self):
        def register(db, intent):
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(intent))
            return "claimed"

        def repeat(db, intent):
            self.assertEqual(intents(db), (astuple(intent),))
            return "pending"

        def restore(db, run, trace, facts, options, budget, start):
            self.assertEqual(intents(db), (astuple(PROBE_INTENT),))
            self.assertEqual(db.execute("SELECT count(*) FROM settlements WHERE run_id=?", (run,)).fetchone(), (1,))
            return ResumeState((*facts, MIRROR.target), (PROBE,), (MIRROR.name,), 2, 21)

        steps = iter((register, repeat))
        policy = Policies(claim_evidence=lambda *args: next(steps)(*args), replay_evidence=restore)
        self.assertIn("结算余额 2，在途预留 2", play(policy, "trace-claim-flow")[1])

    def test_inconsistent_claims_roll_back(self):
        def invalid(db, intent):
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(intent))
            return "busy"

        def settle(db, intent):
            db.execute("DELETE FROM settlements")
            return "pending"

        with inbox() as path, closing(sqlite3.connect(path)) as db:
            seed(path, "trace-claim-repeat")
            create_intents(db)
            for hook in (invalid, settle, Mock(return_value="claimed"), Mock(return_value="ok")):
                with self.assertRaises(ValueError):
                    claim_once(path, hook, PROBE_INTENT)
                self.assertEqual(intents(db), ())
                self.assertEqual(db.execute("SELECT count(*) FROM settlements").fetchone(), (2,))

    def test_reopened_database_excludes_uncommitted_step(self):
        with inbox() as path:
            seed(path, "trace-resume-rollback")
            with closing(sqlite3.connect(path)) as db:
                rows = db.execute("SELECT run_id, tool, tries FROM settlements ORDER BY run_id").fetchall()
                self.assertEqual(rows, [("other", PROBE.name, 1), ("run-7", MIRROR.name, 2)])
        self.assertIn("尝试了 2 次", play(Policies(), "trace-resume-demo")[0])

    def test_read_only_recovery_and_review_stop(self):
        def review(db, run, request, facts, options, budget, start):
            self.assertTrue(db.in_transaction)
            self.assertEqual(db.execute("PRAGMA query_only").fetchone(), (1,))
            self.assertEqual((run, request, budget, start), ("run-7", "t7", 4, 10))
            return ResumeState(facts, tuple(c for c in options if c != MIRROR), (MIRROR.name,), 3, 15, True)

        schedule = Mock()
        lines = play(Policies(replay_evidence=review, schedule_evidence=schedule), "trace-resume-review")
        self.assertIn("等待复核", lines[-1])
        schedule.assert_not_called()

    def test_gap_cannot_be_silently_skipped(self):
        with self.assertRaisesRegex(ValueError, "缺口"):
            play(Policies(replay_evidence=Mock(return_value=None)), "trace-resume-gap")
        policy = Policies(replay_evidence=Mock(side_effect=ValueError("gap")))
        self.assertIn("停止恢复", play(policy, "trace-resume-gap")[0])

    def test_resumed_scheduler_only_receives_unused_tools(self):
        def restore(db, run, request, facts, options, budget, start):
            return ResumeState((*facts, MIRROR.target), tuple(c for c in options if c != MIRROR),
                               (MIRROR.name,), 2, 21)

        def schedule(facts, options, remaining, now, weigh, plan, step):
            self.assertNotIn(MIRROR, options)
            self.assertEqual((remaining, now), (2, 21))
            selected = plan(weigh(facts)[0], facts, options, remaining)
            result = step(selected, remaining, now)
            updated = (*facts, result.finding)
            return Schedule("supported", weigh(updated), updated, (PROBE.name,), result.remaining, result.next_start)

        policy = Policies(replay_evidence=restore, schedule_evidence=schedule,
                          plan_evidence=Mock(return_value=(PROBE.name,)),
                          weigh_reports=Mock(side_effect=[("symptom", (1,)), ("supported", (3, 2))]))
        self.assertIn("仅调用独立探针", play(policy, "trace-resume-flow")[1])
