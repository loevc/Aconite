import unittest
from unittest.mock import Mock

from .pool_trace import Checkout, PoolTiming, play, read_checkout
from .runtime import Policies


class PoolTraceTests(unittest.TestCase):
    def test_demo_preserves_duplicate_observations(self):
        lines = play(Policies(), "pool-time-demo")
        self.assertEqual(lines[1], lines[3])
        self.assertIn("q1", lines[2])
        self.assertIn("SQL", lines[-1])

    def test_replay_distinguishes_timeout_from_holding(self):
        measure = Mock(side_effect=[PoolTiming(800, 200, 50, 150), PoolTiming(500, 0, 0, 0)])
        policy = Policies(measure_checkout=measure)
        lines = play(policy, "pool-time-replay")
        self.assertIn("查询调用占 50 ms", lines[0])
        self.assertIn("未拿到连接", lines[1])
        self.assertEqual([c.args[0] for c in measure.call_args_list],
                         [read_checkout(), Checkout("req-8", 30, None, 530)])
        measure.side_effect = [PoolTiming(800, 200, 80, 120)]
        with self.assertRaisesRegex(ValueError, "重复上报"):
            play(policy, "pool-time-replay")

    def test_overlap_must_be_flagged(self):
        measure = Mock(side_effect=ValueError("重叠"))
        policy = Policies(measure_checkout=measure)
        self.assertIn("暂停", play(policy, "pool-time-invalid")[0])
        _, first, _, extra = measure.call_args.args[0].calls
        self.assertNotEqual(first.call_id, extra.call_id)
        self.assertLess(first.start, extra.start)
        self.assertLess(extra.start, first.end)
        measure.side_effect = None
        with self.assertRaisesRegex(ValueError, "重叠区间"):
            play(policy, "pool-time-invalid")
