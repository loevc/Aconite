import unittest
from unittest.mock import Mock

from .latency_metrics import LatencyBand, play, read_latency
from .runtime import Policies


class LatencyMetricTests(unittest.TestCase):
    def test_demo_exposes_raw_readings(self):
        lines = play(Policies(), "metrics-bucket-demo")
        self.assertIn("db-primary/window-7", lines[0])
        self.assertIn("500000 us", lines[4])
        self.assertIn("500 ms", lines[5])
        self.assertIn("96 次", lines[-1])

    def test_mixed_units_preserve_source_and_tail(self):
        bands = (LatencyBand(100_000, 80), LatencyBand(500_000, 16),
                 LatencyBand(1_000_000, 3), LatencyBand(None, 1))
        normalize = Mock(return_value=bands)
        policy = Policies(normalize_latency=normalize)
        lines = play(policy, "metrics-bucket-mixed")
        normalize.assert_called_once_with(read_latency())
        self.assertIn("16 次", lines[0])
        self.assertIn("具体耗时未知", lines[1])
        normalize.return_value = bands[:-1]
        with self.assertRaisesRegex(ValueError, "累计值"):
            play(policy, "metrics-bucket-mixed")

    def test_conflict_must_be_rejected(self):
        normalize = Mock(side_effect=ValueError("冲突"))
        policy = Policies(normalize_latency=normalize)
        self.assertIn("暂停引用", play(policy, "metrics-bucket-conflict")[0])
        sample = normalize.call_args.args[0]
        self.assertEqual([b.cumulative for b in sample.buckets[-2:]], [96, 97])
        normalize.side_effect = None
        with self.assertRaisesRegex(ValueError, "冲突"):
            play(policy, "metrics-bucket-conflict")
