"""用 asyncio 协程执行内存工具，记录进入、退出和取消。"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from .dialogue import Call, Result
from .runtime import Policies, SAMPLES


Invoke = Callable[[Call], Awaitable[Result]]
BATCH = (Call("a", "logs"), Call("b", "disk"), Call("c", "status"), Call("d", "logs"))
CASES = {
    "serial": (44,), "parallel": (44,), "ordered": (39, 44),
    "single-timeout": (45,), "slow-batch": (44, 45),
}


@dataclass(frozen=True)
class Outcome:
    call: Call
    result: Result | None


@dataclass
class Probe:
    active: int = 0
    peak: int = 0
    started: list[str] = field(default_factory=list)
    finished: list[str] = field(default_factory=list)
    cancelled: list[str] = field(default_factory=list)
    blocked: frozenset[str] = frozenset()

    async def invoke(self, call: Call) -> Result:
        if call.tool not in SAMPLES:
            raise ValueError("未知模拟工具")
        self.started.append(call.key)
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            if call.key in self.blocked:
                await asyncio.Event().wait()
            for _ in range(4 if call.tool == "logs" else 1):
                await asyncio.sleep(0)
            self.finished.append(call.key)
            return Result(call.key, call.tool, SAMPLES[call.tool])
        except asyncio.CancelledError:
            self.cancelled.append(call.key)
            raise
        finally:
            self.active -= 1


async def timed_calls(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.timed is None:
        raise ValueError("单次超时需要 LAB-45")
    probe = Probe(blocked=frozenset({"a"}))
    expired = []

    async def invoke(call):
        outcome = await policy.timed(call, probe.invoke, 0.05 if call.key == "a" else 1)
        if not isinstance(outcome, Outcome) or outcome.call != call:
            raise ValueError("返回结果不属于本次调用")
        if outcome.result is None:
            expired.append(call.key)
            # 占位符仅用于批量收集，形成证据前按调用 ID 排除。
            return Result(call.key, call.tool, "")
        return outcome.result

    if case == "single-timeout":
        results = (await invoke(BATCH[0]),)
    else:
        if policy.batch is None:
            raise ValueError("批量超时需要 LAB-44")
        results = await policy.batch(BATCH, invoke, 2)
    if probe.active:
        raise ValueError("超时后仍有未释放的调用")
    evidence = [r.key for r in results if r.key not in expired]
    return (f"超时 {expired}，取消 {probe.cancelled}", f"可用观察 {evidence}，仍在执行 {probe.active}")


async def exercise(policy: Policies, case: str) -> tuple[str, ...]:
    if case in ("single-timeout", "slow-batch"):
        async with asyncio.timeout(2):
            return await timed_calls(policy, case)
    if policy.batch is None:
        raise ValueError("并发执行需要 LAB-44")
    if case == "ordered" and policy.correlate is None:
        raise ValueError("按调用顺序交接需要 LAB-39")
    probe = Probe()
    limit = 1 if case == "serial" else 2
    async with asyncio.timeout(2):
        results = await policy.batch(BATCH, probe.invoke, limit)
    if probe.active or probe.peak > limit:
        raise ValueError("仍有工具在运行或超过并发上限")
    if case == "ordered":
        results = policy.correlate(BATCH, results)
    return (f"峰值 {probe.peak}，仍在执行 {probe.active}", f"完成顺序 {probe.finished}",
            f"交接顺序 {[item.key for item in results]}")


def play(policy: Policies, case: str) -> tuple[str, ...]:
    try:
        return asyncio.run(exercise(policy, case))
    except TimeoutError as exc:
        raise ValueError("演练超过 2 秒，请检查是否存在未释放的等待") from exc
