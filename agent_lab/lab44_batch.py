"""LAB-44 · 用真正的异步调用替换固定的到达顺序。

为每个调用恰好 await 一次 invoke(call)，同时在执行的调用最多 limit 个。
有足够未完成的调用时应充分利用并发。等待全部完成，按完成顺序返回 Result 元组。
调用 ID 唯一，工具名可重复。本题的工具均成功，空批次返回空元组。
limit 为整数，小于 1 时抛 ValueError，不能启动任务。
提示　对照 Java Semaphore 和 Go 缓冲 channel。区分创建协程与进入工具的时刻。
复盘　限制同时执行数量后，十万条待执行任务是否还会占用大量内存？
"""

import asyncio

from .dialogue import Call, Result
from .parallel import BATCH, Invoke, Probe

HOOK = "batch"


async def solve(calls: tuple[Call, ...], invoke: Invoke, limit: int) -> tuple[Result, ...]:
    raise NotImplementedError("TODO LAB-44")


async def verify():
    for limit in (1, 2, 7):
        probe = Probe()
        actual = await solve(BATCH, probe.invoke, limit)
        assert probe.peak == min(limit, len(BATCH)), "并发度过低或超限"
        assert probe.active == 0, "返回前必须等完全部调用"
        assert sorted(probe.started) == ["a", "b", "c", "d"], "每项只调用一次"
        assert isinstance(actual, tuple) and [r.key for r in actual] == probe.finished, "完成顺序"
        by_key = {r.key: r for r in actual}
        assert by_key["b"] == Result("b", "disk", "100%"), "不能丢失工具数据"
    probe = Probe()
    assert await solve((), probe.invoke, 1) == (), "空批次"
    for invalid in (0, -1):
        try:
            await solve(BATCH, probe.invoke, invalid)
        except ValueError:
            continue
        raise AssertionError("非法并发数")
    assert not probe.started, "非法上限不能调用工具"


def check():
    asyncio.run(asyncio.wait_for(verify(), 2))
