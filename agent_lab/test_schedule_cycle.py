import unittest
from unittest.mock import Mock

from .runtime import Policies
from .schedule_cycle import AFTER, BEFORE, EMPTY, FIRST, cycle_scene


class ScheduleCycleTests(unittest.TestCase):
    def test_two_attempts_with_sqlite_callbacks(self):
        def replay(load, advance, publish, attempts):
            self.assertEqual(attempts, 2)
            self.assertEqual(load(), (7, BEFORE))
            self.assertEqual(advance(BEFORE.pending), FIRST)
            self.assertFalse(publish(7, BEFORE.parked, FIRST))
            self.assertEqual(load(), (8, AFTER))
            self.assertEqual(advance(()), EMPTY)
            self.assertTrue(publish(8, AFTER.parked, EMPTY))
            return 9

        def restore(db, now):
            self.assertTrue(db.in_transaction)
            self.assertEqual(now, 12)
            done = db.execute("SELECT done FROM notices WHERE token='E'").fetchone()[0]
            due = db.execute("SELECT due FROM schedule WHERE token='B'").fetchone()[0]
            self.assertIn((done, due), ((0, 20), (1, None)))
            return AFTER if done else BEFORE

        def execute(db, key, wake):
            self.assertTrue(wake(key, "changed"))
            db.execute("UPDATE notices SET done=1 WHERE token='E'")
            return "applied"

        def tick(pending, now, limit, run):
            if not pending:
                return EMPTY
            self.assertEqual(run(pending[0].key), "applied")
            return FIRST

        def publish(db, version, save):
            self.assertEqual(db.execute("SELECT revision FROM schedule_version").fetchone(), (8,))
            if version == 7:
                return False
            db.execute("UPDATE schedule_version SET revision=9")
            save(db)
            return True

        def save(db, parked, tick):
            self.assertEqual((parked, tick), (AFTER.parked, EMPTY))
            db.execute("DELETE FROM schedule WHERE token NOT IN ('B','C')")
            db.execute("UPDATE schedule SET position=1 WHERE token='C'")
            db.execute("UPDATE schedule SET position=2 WHERE token='B'")

        policy = Policies(schedule_cycle=replay, restore_notices=restore, tick_notices=tick,
                          execute_notice=execute, publish_schedule=publish, save_notices=save)
        for case in ("refresh", "flow"):
            self.assertTrue(cycle_scene(policy, "trace-cycle-" + case))

    def test_busy_and_skipped_reload(self):
        def busy(load, advance, publish, attempts):
            for version, state in ((7, BEFORE), (8, AFTER)):
                self.assertEqual(load(), (version, state))
                self.assertFalse(publish(version, state.parked, advance(state.pending)))

        self.assertTrue(cycle_scene(Policies(schedule_cycle=busy), "trace-cycle-busy"))
        with self.assertRaisesRegex(ValueError, "重新读取"):
            cycle_scene(Policies(schedule_cycle=Mock(return_value=9)), "trace-cycle-refresh")
