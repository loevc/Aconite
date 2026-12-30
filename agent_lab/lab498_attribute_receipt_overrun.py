"""LAB-498 哪些归并块推高了成本？榜单上的金额为什么可能超过净超支？

span 为 (起始批, 结束批, 净超支)，两端包含，净超支为正。rows 是
按批号严格递增的 (批号, 宽限期, 实际成本, 基线成本)。details 是
乱序的 (批号, 块编号, 代次, 实际成本, 基线成本)，每批每块每代至多
一行。两份输入只能各遍历一次。忽略区间外数据。无需完成 LAB-497。

区间内每批必须有汇总行。逐批分别核对实际和基线两列，空明细按
两列均为零计算。还要核对区间净差额与 span 一致。缺批、重复明细
或任一金额不符都抛 ValueError，不交付部分结果。

先按 (块编号, 代次) 跨批累加实际减基线，再按净额分组。正数按
净额降序、编号升序、代次升序取前 k 项，每项为 (编号, 代次, 净额)。
返回 (榜单元组, 未上榜正数之和, 所有负数的绝对值之和)。零不入榜。
k 为非负整数。金额均为整数。无需查询数据库。

提示　类比 Java 后端的账单核对。想想两列同增一笔时只查差额会漏掉
什么。复盘　如何从有限榜单、其余超支和节省额还原区间净超支？
"""

from collections.abc import Iterable

HOOK = "attribute_receipt_overrun"
Row = tuple[int, int, int, int]
Detail = tuple[int, int, int, int, int]
Entry = tuple[int, int, int]


def solve(span: tuple[int, int, int], rows: Iterable[Row], details: Iterable[Detail],
          k: int) -> tuple[tuple[Entry, ...], int, int]:
    raise NotImplementedError("TODO LAB-498")


def check():
    span = (3, 5, 8)
    rows = ((2, 1, 7, 4), (3, 2, 25, 20), (4, 0, 0, 0), (5, 2, 23, 20))
    details = ((5, 4, 2, 2, 5), (3, 4, 2, 16, 8), (9, 1, 1, 99, 0),
               (5, 4, 3, 10, 5), (3, 8, 1, 9, 12), (5, 6, 1, 11, 10))
    assert solve(span, iter(rows), iter(details), 0) == ((), 11, 3)
    assert solve(span, iter(rows), iter(details), 1) == (((4, 2, 5),), 6, 3)
    assert solve(span, iter(rows), iter(details), 8) == (
        ((4, 2, 5), (4, 3, 5), (6, 1, 1)), 0, 3)
    for target, totals, items in (
        ((3, 5, 9), rows, details),
        (span, rows[:2] + rows[3:], details),
        (span, rows, details + ((5, 4, 2, 0, 0),)),
        (span, rows, details + ((4, 7, 1, 1, 1),)),
        (span, ((3, 2, 24, 20), rows[2], (5, 2, 24, 20)), details),
    ):
        try:
            solve(target, iter(totals), iter(items), 2)
        except ValueError:
            continue
        raise AssertionError("账单未核对通过时应拒绝归因")
