"""检查异步探针与练习接线。"""

import asyncio
import unittest
from unittest.mock import AsyncMock, Mock

from .dialogue import Call, Result
from .parallel import BATCH, REPLICAS, Outcome, Probe, cancel_race, exercise, shared_read
from .runtime import Policies


class ParallelTest(unittest.IsolatedAsyncioTestCase):
    async def test_partial_prompt_does_not_drop_empty_response(self):
        async def batch(calls, invoke, limit):
            return (await invoke(calls[3]), await invoke(calls[0]))

        async def timing(call, read, seconds):
            return Outcome(call, None if call.key == "a" else await read(call))

        encoded = (Result("d", "logs", "empty"), Result("a", "logs", "expired"))
        policy = Policies(batch=batch, timed=timing, envelope=Mock(side_effect=encoded),
                          correlate=Mock(return_value=encoded[::-1]), messages=Mock(return_value=()))
        await exercise(policy, "partial-prompt")
        first, second = policy.envelope.call_args_list
        self.assertEqual(first.args[0].result.text, "")
        self.assertIsNone(second.args[0].result)
        policy.correlate.assert_called_once_with(BATCH, encoded)
        self.assertEqual(policy.messages.call_args.args[2][0].results, encoded[::-1])

    async def test_shared_probe_counts_unmerged_requests(self):
        async def separate(pool, call, invoke):
            return await invoke(call)

        for cancel in (True, False):
            before = asyncio.all_tasks()
            stats = await shared_read(Policies(shared=separate), cancel)
            self.assertEqual(stats.started, 2)
            self.assertEqual(stats.keys, ("b",) if cancel else ("a", "b"))
            self.assertEqual(asyncio.all_tasks(), before)

    async def test_unfinished_lesson_does_not_wait_for_missing_query(self):
        before = asyncio.all_tasks()
        policy = Policies(shared=AsyncMock(side_effect=NotImplementedError))
        async with asyncio.timeout(1):
            with self.assertRaises(NotImplementedError):
                await shared_read(policy, False)
        self.assertEqual(asyncio.all_tasks(), before)

    async def test_cancellation_probe_waits_for_all_replicas(self):
        async def blocked(calls, invoke):
            self.assertEqual(calls, REPLICAS)
            async with asyncio.TaskGroup() as group:
                for call in calls:
                    group.create_task(invoke(call))

        before = asyncio.all_tasks()
        async with asyncio.timeout(1):
            self.assertEqual(await cancel_race(blocked), 3)
        self.assertEqual(asyncio.all_tasks(), before)

    async def test_swallowed_parent_cancellation_is_not_success(self):
        async def swallows(calls, invoke):
            try:
                await asyncio.gather(*(invoke(call) for call in calls))
            except asyncio.CancelledError:
                return None

        async with asyncio.timeout(1):
            with self.assertRaisesRegex(ValueError, "吞掉"):
                await cancel_race(swallows)

    async def test_timeout_not_counted_as_evidence(self):
        policy = Policies(timed=AsyncMock(return_value=Outcome(BATCH[0], None)))
        lines = await exercise(policy, "single-timeout")
        self.assertIn("可用观察 []", lines[-1])
        self.assertEqual(policy.timed.await_args.args[2], 0.05)

    async def test_batch_keeps_unaffected_observations(self):
        async def fixed_batch(calls, invoke, limit):
            self.assertEqual(limit, 2)
            return (await invoke(calls[0]), await invoke(calls[1]))

        policy = Policies(batch=fixed_batch, timed=AsyncMock(side_effect=[
            Outcome(BATCH[0], None), Outcome(BATCH[1], Result("b", "disk", "100%"))]))
        lines = await exercise(policy, "slow-batch")
        self.assertIn("可用观察 ['b']", lines[-1])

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
