"""LAB-106 · 共享读取之后，按每个请求自己的范围和上限分发结果。

group 是同一个授权上下文的请求，key 唯一。rows 已按 (minute, seq) 严格降序，
seq 唯一。每个请求仅接收同服务、在 [start,end) 中且 seq 不超过 watermark
的记录，按输入顺序取至多 scope.limit 条。返回 key 到 seq 元组的字典。
没有命中也保留键。某行可以同时属于多个请求。不要提前截断整个结果集。
提示　类比 Java 批量加载器，每个调用方都有独立的过滤条件和容量。
复盘　若读取时只取所有请求 limit 的最大值，较早时间段的请求会发生什么？
"""

from .grouped import Request
from .logtool import Log, Scope

HOOK = "distribute"


def solve(group: tuple[Request, ...], rows: tuple[Log, ...]) -> dict[str, tuple[int, ...]]:
    raise NotImplementedError("TODO LAB-106")


def check():
    group = (Request("wide", "j", 8, Scope("db", 2, 6, 2)),
             Request("late", "j", 8, Scope("db", 4, 5, 1)),
             Request("early", "j", 8, Scope("db", 1, 3, 1)),
             Request("empty", "j", 8, Scope("db", 3, 4, 1)))
    rows = (Log(9, "db", 5, "x"), Log(8, "other", 5, "x"), Log(3, "db", 5, "a"),
            Log(7, "db", 4, "b"), Log(5, "db", 4, "c"), Log(6, "db", 2, "d"))
    assert solve(group, rows) == {"wide": (3, 7), "late": (7,), "early": (6,), "empty": ()}
    assert solve(group, ()) == {"wide": (), "late": (), "early": (), "empty": ()}
    assert solve((), rows) == {}
