"""LAB-45 · 将单个工具的等待限制在期限内。

seconds 为正数，单位秒。调用 invoke(call) 一次。正常返回时构造 Outcome(call, result)。
只有本层等待期限耗尽时才返回 Outcome(call, None)，返回前要等被取消的调用释放资源。
工具主动抛出的 TimeoutError 等异常要原样传播，外层取消也不能吞掉。
提示　研究 asyncio.timeout 上下文对象的 expired()。仅靠异常类型能区分两种超时吗？
复盘　如果下游已经写入数据，本地超时能否当作没有执行过的证据？
"""

import asyncio

from .dialogue import Call, Result
from .parallel import Invoke, Outcome, Probe

HOOK = "timed"


async def solve(call: Call, invoke: Invoke, seconds: float) -> Outcome:
    raise NotImplementedError("TODO LAB-45")


async def verify():
    call = Call("slow", "logs")
    probe = Probe(blocked=frozenset({"slow"}))
    assert await solve(call, probe.invoke, 0.03) == Outcome(call, None), "本层超时"
    assert probe.cancelled == ["slow"] and probe.active == 0, "取消并等待释放"
    fast = Call("fast", "disk")
    result = await solve(fast, probe.invoke, 1)
    assert result == Outcome(fast, Result("fast", "disk", "100%")), "保留成功结果"
    assert probe.started == ["slow", "fast"], "不能偷偷重试"
    for fault in (TimeoutError("upstream"), RuntimeError("other"), asyncio.CancelledError()):
        async def fail(_):
            raise fault

        try:
            await solve(call, fail, 1)
        except BaseException as exc:
            assert exc is fault, "原样传递异常"
        else:
            raise AssertionError("吞掉了上游异常")


def check():
    asyncio.run(asyncio.wait_for(verify(), 2))
