"""LAB-47 · 共享同一次只读查询，但隔离等待者的取消。

pool 由请求协调器持有，仅在同一事件循环、同一用户、同一工单、相同工具参数下共享。
键是工具名，值是执行 invoke 的 Task。已有未完成任务时复用，否则新建并登记。
任务完成后清除自己的登记，不能删掉后来替换的新任务。协调器负责兜底回收。
任一等待者取消时必须传播取消，不能连带取消共享任务。失败要传播，不缓存结果或异常。
返回 Result 应保留当前调用方的 key、tool 和共享查询返回的 text。
提示　对照 Go singleflight。研究 asyncio.shield 与 Task.add_done_callback 的职责。
复盘　若用户身份和工具参数不再相同，把工具名当唯一键会有什么后果？
"""

import asyncio

from .dialogue import Call, Result
from .parallel import Invoke, Pool, shared_read
from .runtime import Policies

HOOK = "shared"


async def solve(pool: Pool, call: Call, invoke: Invoke) -> Result:
    raise NotImplementedError("TODO LAB-47")


async def verify():
    policy = Policies(shared=solve)
    for cancel in (False, True):
        stats = await shared_read(policy, cancel)
        assert stats.started == 1, "同一工具只能启动一次"
        assert stats.keys == (("b",) if cancel else ("a", "b")), "保留等待者的调用 ID"
        assert stats.remaining == 0, "完成任务不能留在池中"
    pool = {}
    calls = []

    async def fail(call):
        calls.append(call.key)
        raise OSError("unavailable")

    for key in ("a", "b"):
        try:
            await solve(pool, Call(key, "disk"), fail)
        except OSError:
            await asyncio.sleep(0)
            assert not pool, "失败任务也必须清除"
        else:
            raise AssertionError("调用异常需要传播")
    assert calls == ["a", "b"], "失败后允许重新发起"
    entered = asyncio.Event()
    release = asyncio.Event()

    async def slow(call):
        entered.set()
        await release.wait()
        return Result(call.key, call.tool, "old")

    reader = asyncio.create_task(solve(pool, Call("old", "logs"), slow))
    await entered.wait()
    assert "logs" in pool, "运行中的任务应登记在池内"
    replacement = asyncio.create_task(asyncio.sleep(0, result=Result("new", "logs", "new")))
    pool["logs"] = replacement
    release.set()
    await asyncio.gather(reader, replacement)
    await asyncio.sleep(0)
    assert pool.get("logs") is replacement, "旧任务完成不能移除新登记"


def check():
    asyncio.run(asyncio.wait_for(verify(), 2))
