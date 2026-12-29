import unittest
from unittest.mock import Mock

from .runtime import Policies
from .schedule_version import cas_scene


class ScheduleVersionTests(unittest.TestCase):
    def test_two_readers_and_interrupted_publication(self):
        def publish(db, expected, save):
            self.assertEqual(expected, 7)
            if next(roles) == "late":
                return False
            db.execute("UPDATE schedule_version SET revision=8")
            save(db)
            return True

        def snapshot(db, parked, tick):
            self.assertEqual((parked[0][1], tick.parked[0][1]), ("C", "E"))
            db.execute("DELETE FROM schedule WHERE token NOT IN ('B','C','E')")
            db.execute("UPDATE schedule SET position=3, due=NULL, failures=4 WHERE token='E'")

        policy = Policies(publish_schedule=publish, save_notices=snapshot)
        for case in ("stale", "rollback", "flow"):
            with self.subTest(case=case):
                roles = iter(("first",) if case == "rollback" else ("first", "late"))
                self.assertTrue(cas_scene(policy, "trace-cas-" + case))
                self.assertIsNone(next(roles, None))

    def test_save_before_version_change_fails(self):
        def premature(db, expected, save):
            save(db)
            return True

        with self.assertRaisesRegex(ValueError, "推进版本"):
            cas_scene(Policies(publish_schedule=premature), "trace-cas-stale")

    def test_stale_writer_cannot_touch_any_row(self):
        def scripted(db, expected, save):
            db.execute("UPDATE schedule_version SET revision=8")
            if next(first):
                save(db)
                return True
            return False

        first = iter((True, False))
        with self.assertRaisesRegex(ValueError, "不写入"):
            cas_scene(Policies(publish_schedule=scripted), "trace-cas-stale")
        with self.assertRaisesRegex(ValueError, "首次发布"):
            cas_scene(Policies(publish_schedule=Mock(return_value=False)), "trace-cas-stale")
