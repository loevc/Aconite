"""用 asyncio 协程执行内存工具，记录进入、退出和取消。"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from .dialogue import Call, QUESTION, Result, SYSTEM, Turn, render
from .runtime import Policies, SAMPLES


Invoke = Callable[[Call], Awaitable[Result]]
Pool = dict[str, asyncio.Task[Result]]
BATCH = (Call("a", "logs"), Call("b", "disk"), Call("c", "status"), Call("d", "logs"))
REPLICAS = tuple(Call(key, "status") for key in ("primary", "backup", "mirror"))
CASES = {
    "serial": (44,), "parallel": (44,), "ordered": (39, 44),
    "single-timeout": (45,), "slow-batch": (44, 45),
    "replicas": (46,), "cancel-batch": (46,),
    "shared": (47,), "leave": (47,),
    "partial-prompt": (39, 40, 44, 45, 48),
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
    prompt = case == "partial-prompt"
    if prompt and not (policy.envelope and policy.correlate and policy.messages):
        raise ValueError("部分结果交接需要 LAB-39、40、48")

    async def read(call):
        result = await probe.invoke(call)
        if prompt and call.key == "d":
            return Result(call.key, call.tool, "")
        return result

    async def invoke(call):
        outcome = await policy.timed(call, read, 0.05 if call.key == "a" else 1)
        if not isinstance(outcome, Outcome) or outcome.call != call:
            raise ValueError("返回结果不属于本次调用")
        if outcome.result is None:
            expired.append(call.key)
        if prompt:
            return policy.envelope(outcome)
        if outcome.result is None:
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
    if prompt:
        ordered = policy.correlate(BATCH, results)
        turn = Turn("并行只读检查 a=logs b=disk c=status d=logs", ordered)
        return render(policy.messages(SYSTEM, QUESTION, (turn,)))
    evidence = [r.key for r in results if r.key not in expired]
    return (f"超时 {expired}，取消 {probe.cancelled}", f"可用观察 {evidence}，仍在执行 {probe.active}")


async def cancel_race(race) -> int:
    """等待子调用进入阻塞点，再从外部取消整次决策。"""
    probe = Probe(blocked=frozenset(call.key for call in REPLICAS))
    started = asyncio.Event()

    async def invoke(call):
        if probe.active + 1 == len(REPLICAS):
            started.set()
        return await probe.invoke(call)

    parent = asyncio.create_task(race(REPLICAS, invoke))
    try:
        await started.wait()
        parent.cancel()
        try:
            await parent
        except asyncio.CancelledError:
            if probe.active:
                raise ValueError("父任务结束后仍有工具未释放")
            return len(probe.cancelled)
        raise ValueError("父任务吞掉了取消")
    finally:
        if not parent.done():
            parent.cancel()
        await asyncio.gather(parent, return_exceptions=True)


@dataclass(frozen=True)
class SharedStats:
    started: int
    keys: tuple[str, ...]
    remaining: int


async def shared_read(policy: Policies, cancel: bool) -> SharedStats:
    if policy.shared is None:
        raise ValueError("共享读取需要 LAB-47")
    pool: Pool = {}
    release = asyncio.Event()
    entered = asyncio.Event()
    attempts = []

    async def invoke(call):
        attempts.append(call.key)
        entered.set()
        await release.wait()
        return Result(call.key, call.tool, SAMPLES[call.tool])

    readers = [asyncio.create_task(policy.shared(pool, Call(key, "disk"), invoke))
               for key in ("a", "b")]
    ready = asyncio.create_task(entered.wait())
    try:
        await asyncio.wait([ready, *readers], return_when=asyncio.FIRST_COMPLETED)
        for reader in readers:
            if reader.done():
                reader.result()
                raise ValueError("工具返回前等待者已结束")
        if cancel:
            readers[0].cancel()
            await asyncio.sleep(0)
        release.set()
        outcomes = await asyncio.gather(*readers, return_exceptions=True)
        await asyncio.sleep(0)
        keys = []
        for index, item in enumerate(outcomes):
            if cancel and index == 0:
                if not isinstance(item, asyncio.CancelledError):
                    raise ValueError("等待者未传播取消")
                continue
            if item != Result(("a", "b")[index], "disk", SAMPLES["disk"]):
                raise ValueError("等待者未收到自己的结果")
            keys.append(item.key)
        return SharedStats(len(attempts), tuple(keys), len(pool))
    finally:
        release.set()
        tasks = [ready, *readers, *pool.values()]
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def exercise(policy: Policies, case: str) -> tuple[str, ...]:
    if case in ("shared", "leave"):
        async with asyncio.timeout(2):
            stats = await shared_read(policy, case == "leave")
            return (f"实际查询 {stats.started} 次，收到结果 {stats.keys}，池中剩余 {stats.remaining}",)
    if case in ("replicas", "cancel-batch"):
        if policy.race is None:
            raise ValueError("副本竞速需要 LAB-46")
        async with asyncio.timeout(2):
            if case == "cancel-batch":
                count = await cancel_race(policy.race)
                return (f"父任务已取消，已取消工具 {count} 个",)
            probe = Probe(blocked=frozenset({"primary", "backup"}))
            winner = await policy.race(REPLICAS, probe.invoke)
            if probe.active or winner is None:
                raise ValueError("没有赢家或仍有工具未清理")
            return (f"首个可用副本 {winner.key}，已取消 {sorted(probe.cancelled)}",)
    if case in ("single-timeout", "slow-batch", "partial-prompt"):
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
