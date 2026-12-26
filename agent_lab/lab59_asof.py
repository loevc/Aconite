"""LAB-59 · 故障复盘时，别让迟到的记录改变当时的决策依据。

rows 是同一服务的记录，key 唯一，输入未排序。返回同时满足以下条件的全部 key，
保持输入顺序。事实在 at 时已经生效，且在 known 时已经入库。两条边界都包含等号。
允许提前登记未来的变更。保留同一字段的多个版本，暂不决定谁覆盖谁。
提示　把两个时间参数想成 Java DAO 查询里的独立谓词。
复盘　如果复盘时只按生效时间过滤，会怎样高估当时 Agent 的判断能力？
"""

from .timeline import Record

HOOK = "asof"


def solve(rows: tuple[Record, ...], at: int, known: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-59")


def check():
    rows = (Record("b", "disk", "full", 7, 11), Record("a", "disk", "ok", 2, 3),
            Record("c", "status", "up", 12, 4))
    assert solve(rows, 7, 10) == ("a",), "迟到与预登记"
    assert solve(rows, 7, 11) == ("b", "a"), "边界与输入顺序"
    assert solve(rows, 12, 4) == ("a", "c"), "预登记已生效"
    assert solve(rows, 1, 30) == (), "尚未生效"
    assert solve((), 8, 8) == ()
