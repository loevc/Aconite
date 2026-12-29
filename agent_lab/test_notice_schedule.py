import unittest
from unittest.mock import Mock

from .notice_effects import KEY
from .notice_schedule import NoticeSlot, NoticeTick, backoff_scene
from .runtime import Policies


class NoticeScheduleTests(unittest.TestCase):
    def test_four_failures_and_early_parking(self):
        def replay(pending, now, limit, run):
            self.assertEqual((now, limit), (pending[0].due, 1))
            self.assertEqual(run(KEY), "retry")
            return next(script)

        script = iter((NoticeTick((NoticeSlot(KEY, 12, 1),), ()),
                       NoticeTick((NoticeSlot(KEY, 16, 2),), ()),
                       NoticeTick((NoticeSlot(KEY, 24, 3),), ()), NoticeTick((), (KEY,))))
        lines = backoff_scene(Policies(tick_notices=replay), "trace-backoff-park")
        self.assertIn("24", lines[0])
        with self.assertRaisesRegex(ValueError, "隔离"):
            backoff_scene(Policies(tick_notices=Mock(return_value=NoticeTick((), (KEY,)))),
                          "trace-backoff-park")

    def test_lost_reply_does_not_block_others(self):
        a, b, c = KEY, (KEY[0], "B"), (KEY[0], "C")
        later = NoticeSlot(a, 12, 1)

        def replay(pending, now, limit, run):
            key, expected, rest = next(script)
            self.assertEqual(limit, 1)
            self.assertIn(key, [item.key for item in pending])
            self.assertEqual(run(key), expected)
            return NoticeTick(rest, ())

        def execute(db, key, downstream):
            if not seen:
                with self.assertRaises(TimeoutError):
                    downstream(key, "changed")
                seen.append(key)
                return "retry"
            self.assertTrue(downstream(key, "changed"))
            db.execute("UPDATE notices SET done=1 WHERE token=?", (key[1],))
            return "applied"

        seen = []
        policy = Policies(tick_notices=replay, execute_notice=execute)
        for case in ("fair", "flow"):
            script = iter(((a, "retry", (NoticeSlot(b, 10), NoticeSlot(c, 11), later)),
                           (b, "applied", (NoticeSlot(c, 11), later)),
                           (c, "done" if case == "fair" else "applied", (later,)),
                           (a, "applied", ())))
            self.assertTrue(backoff_scene(policy, "trace-backoff-" + case))
            self.assertIsNone(next(script, None))
        self.assertEqual(seen, [a])
