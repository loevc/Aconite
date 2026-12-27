"""LAB-107 · 共享读取何时可以提前停止？

group 是同一服务和快照的一批请求，results 是 LAB-106 对已读取前缀的正确结果，
last 是刚刚处理的日志。后续记录按 (minute, seq) 严格降序到来，可能仍在同一分钟。
只利用各请求是否已满和时间下界做保守判断，不猜测下一条日志或剩余序号。
若每个请求都已拿满，或对它而言已经越过最早可读分钟，则返回 True；
只要还有一个可能得到更多结果就返回 False。空组返回 True。不要改写输入。
提示　类比 Go 里多个订阅者共享同一个流，先分别判断每个订阅者能否结束。
复盘　当所有请求都提前结束时，为什么不能据此断言整个查询区间没有其他事件？
"""

from .grouped import Request
from .logtool import Log, Scope

HOOK = "satisfied"


def solve(group: tuple[Request, ...], results: dict[str, tuple[int, ...]], last: Log) -> bool:
    raise NotImplementedError("TODO LAB-107")


def check():
    older = Request("a", "j", 20, Scope("api", 2, 6, 1))
    newer = Request("b", "j", 20, Scope("api", 6, 9, 2))
    group = (older, newer)
    edge = Log(8, "api", 6, "x")
    assert solve(group, {"a": (), "b": (10, 8)}, edge) is False, "尚未到达早期窗口"
    assert solve((newer,), {"b": (8,)}, edge) is False, "同分钟仍可能有下一条"
    assert solve((newer,), {"b": (10, 8)}, edge) is True
    partial = {"a": (7,), "b": (8,)}
    assert solve(group, partial, Log(7, "api", 5, "y")) is True, "满额和越界可同时成立"
    assert partial == {"a": (7,), "b": (8,)}
    assert solve((), {}, edge) is True
