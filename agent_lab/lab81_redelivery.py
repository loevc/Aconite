"""LAB-81 · 工具已经发出，下一批又收到同一请求，如何避免重复执行？

records 是同一任务的内存快照，每个 request 最多一条，顺序不定。调用前先占位，
成功保存后 observation 才有值。没有该请求时返回 dispatch。已有记录时，
工具不同优先返回 conflict；工具相同且已有观察返回 reuse，否则返回 reconcile，
等待人工或下游对账。空字符串观察也是已保存的结果。不同请求可以调用相同工具。
提示　类比 Go 消费者处理消息重投。客户端丢失结果时，下游可能已经完成操作。
复盘　模拟器串行处理两个批次。若多个进程同时读到空快照，需要怎样保证互斥？
"""

from .routing import Dispatch
from .runtime import Event

HOOK = "redelivery"


def solve(records: tuple[Dispatch, ...], request: str, tool: str) -> str:
    raise NotImplementedError("TODO LAB-81")


def check():
    pending = Dispatch("b", "logs")
    done = Dispatch("a", "logs", Event("logs", ""))
    rows = (pending, done)
    assert solve((), "c", "disk") == "dispatch"
    assert solve(rows, "c", "logs") == "dispatch", "不能只按工具名去重"
    assert solve(rows, "a", "logs") == "reuse", "空内容也已完成"
    assert solve(rows[::-1], "b", "logs") == "reconcile", "结果未知不能盲重试"
    assert solve(rows, "a", "disk") == "conflict"
    assert solve(rows, "b", "disk") == "conflict", "冲突优先于对账"
