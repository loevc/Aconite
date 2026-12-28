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
