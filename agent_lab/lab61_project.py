"""LAB-61 · 选择当前版本的全部证据，避免用写入顺序裁决冲突。

rows 已完成可见性和撤回检查。只考虑指定 field，取其最大 effective 对应的
全部 key，按 key 字典序升序返回元组。即使 value 相同也保留不同来源；
若 value 不同，运行时会标记冲突。无匹配字段则返回空元组。
提示　类比 SQL 窗口函数，想想 RANK 和 ROW_NUMBER 对并列值的区别。
复盘　为什么仅靠 recorded 最大的记录不能确定服务最近一次的实际状态？
"""

from .timeline import Record

HOOK = "project"


def solve(rows: tuple[Record, ...], field: str) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-61")


def check():
    rows = (Record("c", "disk", "ok", 4, 5), Record("b", "disk", "full", 4, 7),
            Record("x", "disk", "full", 1, 9), Record("a", "disk", "ok", 4, 4),
            Record("y", "logs", "busy", 8, 8))
    assert solve(rows, "disk") == ("a", "b", "c"), "并列生效，含重复值"
    assert solve(rows[::-1], "disk") == ("a", "b", "c"), "乱序回放"
    assert solve(rows, "logs") == ("y",)
    assert solve(rows, "status") == ()
    assert solve((), "status") == ()
