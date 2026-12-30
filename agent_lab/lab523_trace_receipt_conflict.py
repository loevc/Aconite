"""LAB-523 报告标记了冲突，怎样用两条原始记录让审查人复现？

rows 是同一报告的一次性记录流，元素为 (版本号, 记录编号, 结论)。
版本号为非负偶数，记录编号为全局唯一的非负整数，重投记录完全
相同。结论为 ("verified", None)、("gap", 档位) 或 ("unknown", 档位)。
只接收原始复核记录，比较结论时包括档位。无需完成 LAB-522。

只保留最高版本的证据。若结论一致，返回仅含最小编号记录的元组。
若有冲突，返回两条结论不同的完整记录，按编号递增排列，并要求
编号对的字典序最小。空流返回 ()。结果可直接作为下一批的输入。

一次扫描，除当前项外最多保留两条记录，不按编号建表或排序全流。
提示　类比 Go 中分片处理日志。若更小的编号最后才出现，它与原来
的第一条结论相同或不同，分别有哪些记录仍可能成为第二条？
复盘　为何只保留编号最小的两条记录可能丢失冲突？
"""

from collections.abc import Iterable
from itertools import permutations

HOOK = "trace_receipt_conflict"
Row = tuple[int, int, tuple[str, int | None]]


def solve(rows: Iterable[Row]) -> tuple[Row, ...]:
    raise NotImplementedError("TODO LAB-523")


def check():
    a = (4, 1, ("gap", 0))
    b = (4, 2, ("gap", 0))
    c = (4, 5, ("gap", 1))
    d = (4, 9, ("verified", None))
    fresh = (6, 12, ("unknown", 1))
    assert solve(iter(())) == ()
    assert solve(iter((b, a, b, a))) == (a,)
    assert solve(iter((a, c, fresh, d))) == (fresh,)
    assert solve(iter(((0, 0, ("unknown", 0)),))) == ((0, 0, ("unknown", 0)),)
    for order in permutations((a, b, c, d)):
        assert solve(iter(order)) == (a, c), order
        left = solve(iter(order[:2]))
        right = solve(iter(order[2:]))
        assert solve(iter(right + left + right)) == (a, c), order
    assert solve((4, i, ("gap", int(i == 19999))) for i in reversed(range(20000))) == (
        (4, 0, ("gap", 0)), (4, 19999, ("gap", 1)))
