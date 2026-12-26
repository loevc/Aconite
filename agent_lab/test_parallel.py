"""检查异步探针与练习接线。"""

import asyncio
import unittest
from unittest.mock import AsyncMock, Mock

from .dialogue import Call, Result
from .parallel import BATCH, Probe, exercise
from .runtime import Policies


class ParallelTest(unittest.IsolatedAsyncioTestCase):
    async def test_probe_reports_actual_overlap(self):
        probe = Probe()
        logs = asyncio.create_task(probe.invoke(BATCH[0]))
        disk = asyncio.create_task(probe.invoke(BATCH[1]))
        await asyncio.gather(logs, disk)
        self.assertEqual(probe.finished, ["b", "a"])
        self.assertEqual((probe.peak, probe.active), (2, 0))

    async def test_cancelling_blocked_probe_releases_capacity(self):
        probe = Probe(blocked=frozenset({"a"}))
        task = asyncio.create_task(probe.invoke(BATCH[0]))
        await asyncio.sleep(0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(probe.cancelled, ["a"])
        self.assertEqual(probe.active, 0)

    async def test_ordered_scenario_hands_batch_to_correlation(self):
        results = (Result("b", "disk", "100%"), Result("a", "logs", "no space"))
        policy = Policies(batch=AsyncMock(return_value=results), correlate=Mock(return_value=results[::-1]))
        lines = await exercise(policy, "ordered")
        policy.correlate.assert_called_once_with(BATCH, results)
        self.assertEqual(policy.batch.await_args.args[2], 2)
        self.assertEqual(lines[-1], "交接顺序 ['a', 'b']")

    async def test_unregistered_tool_never_enters_probe(self):
        probe = Probe()
        with self.assertRaises(ValueError):
            await probe.invoke(Call("x", "restart"))
        self.assertEqual(probe.started, [])
