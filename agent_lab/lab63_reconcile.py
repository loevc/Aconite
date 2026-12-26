"""LAB-63 · 现场核验不能改写历史。

rows 是历史状态投影。events 按执行顺序记录本轮成功的工具观察。
只用最后一次 status 作比较。没有 status 返回 unchecked，即使没有历史也一样。
有现场状态但历史为空返回 new。历史仅有一个不同取值时，现场一致返回 same，
否则 changed。历史有多个不同取值时，若现场值在其中返回 supported，否则 novel。
结果只描述值之间的关系，不能据此断言何时发生了故障或删除证据。
提示　类比 Java 事件流的按键归约，注意最后一条事件可能来自其他工具。
复盘　如果将策略拒绝或工具超时也当成 stopped，会产生怎样的错误反馈循环？
"""

from .runtime import Event
from .timeline import Record

HOOK = "reconcile"


def solve(rows: tuple[Record, ...], events: tuple[Event, ...]) -> str:
    raise NotImplementedError("TODO LAB-63")


def check():
    a = Record("a", "status", "up", 4, 5)
    b = Record("b", "status", "up", 4, 6)
    c = Record("c", "status", "down", 4, 7)
    up, down, log = Event("status", "up"), Event("status", "down"), Event("logs", "up")
    assert solve((), ()) == "unchecked"
    assert solve((a,), (log,)) == "unchecked", "字段不可混用"
    assert solve((), (up,)) == "new"
    assert solve((a, b), (up,)) == "same", "多个来源共识"
    assert solve((a, b), (up, down, log)) == "changed", "最后一次状态"
    assert solve((a, c), (down,)) == "supported"
    assert solve((a, c), (Event("status", "starting"),)) == "novel"
