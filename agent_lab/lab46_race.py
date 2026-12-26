"""LAB-46 · 竞速读取多个只读副本，返回首个可用结果。

calls 为同一个工具的不同副本请求，ID 唯一。并发启动全部调用，每项一次。
跳过 OSError（包括 TimeoutError）和 text 全空白的结果。第一个非空白结果胜出，
同时成功可任选其一。全部无效或没有调用时返回 None。其余异常与父任务取消向上传播。
每个出口都要取消未完成的子任务并等待它们清理，回收已完成任务的异常。
提示　对照 Go 的 context.WithCancel。发出 cancel 请求与等待协程 finally 完成是两步。
复盘　首个可用结果不一定最新。若需要强一致性，应该怎样重新设计验收条件？
"""

import asyncio

from .dialogue import Call, Result
from .parallel import Invoke, REPLICAS, cancel_race

HOOK = "race"


async def solve(calls: tuple[Call, ...], invoke: Invoke) -> Result | None:
    raise NotImplementedError("TODO LAB-46")


async def verify():
    entered = set()
    released = set()
    all_started = asyncio.Event()

    async def replica(call):
        assert call.key not in entered, "同一副本不能重复启动"
        entered.add(call.key)
        if len(entered) == len(REPLICAS):
            all_started.set()
        try:
            await all_started.wait()
            if call.key == "primary":
                await asyncio.Event().wait()
            if call.key == "backup":
                raise OSError("offline")
            await asyncio.sleep(0)
            return Result(call.key, call.tool, "ok")
        finally:
            await asyncio.sleep(0)
            released.add(call.key)

    winner = await solve(REPLICAS, replica)
    assert winner == Result("mirror", "status", "ok"), "忽略失败的副本"
    assert released == {call.key for call in REPLICAS}, "返回前等待所有清理"

    async def unavailable(call):
        if call.key == "backup":
            raise TimeoutError
        return Result(call.key, call.tool, "  ")

    assert await solve(REPLICAS, unavailable) is None, "全不可用"
    assert await solve((), unavailable) is None, "空输入"
    fault = ValueError("bad configuration")

    async def broken(_):
        raise fault

    try:
        await solve(REPLICAS[:1], broken)
    except ValueError as exc:
        assert exc is fault, "保留原异常"
    else:
        raise AssertionError("不可吞掉配置错误")
    cancelled = await cancel_race(solve)
    assert cancelled == len(REPLICAS), "父任务取消后仍有调用存活"


def check():
    asyncio.run(asyncio.wait_for(verify(), 2))
