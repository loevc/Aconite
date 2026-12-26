"""LAB-60 · 撤回单条误报，避免误删整条服务历史。

rows 已通过双时间筛选。每张撤回单从 recorded <= known 起永久排除 target
对应的 key。返回剩余 key 元组，顺序不变。撤回单可能乱序、重复、指向不可见记录。
保留同一字段的其他版本。不要根据事实的生效时间决定撤回是否已知。
提示　类比 Go 消费者处理重复的撤销消息，考虑用什么做幂等键。
复盘　如果只保存每个字段最新一条记录，撤回之后还能重新投影吗？
"""

from .timeline import Record, Retraction

HOOK = "retract"


def solve(rows: tuple[Record, ...], notices: tuple[Retraction, ...],
          known: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-60")


def check():
    rows = (Record("z", "disk", "ok", 2, 3), Record("b", "disk", "full", 4, 5),
            Record("a", "logs", "busy", 3, 4))
    notices = (Retraction("b", 12), Retraction("other", 1), Retraction("b", 8),
               Retraction("a", 9), Retraction("b", 8))
    assert solve(rows, notices, 7) == ("z", "b", "a"), "未来撤回"
    assert solve(rows, notices, 8) == ("z", "a"), "按 ID 撤回"
    assert solve(rows, notices, 9) == ("z",), "跨字段"
    assert solve(rows, (), 20) == ("z", "b", "a")
    assert solve((), notices, 20) == ()
