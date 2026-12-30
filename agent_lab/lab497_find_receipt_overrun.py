"""LAB-497 回测总成本下降，哪一段连续工单仍然最费钱？

rows 是只能遍历一次的 LAB-496 评估行，格式为 (批下标, 宽限期,
实际成本, 基线成本)。批下标严格递增，可能因日志缺失而跳号。
从中找连续 minimum 到 maximum 批（含两端），使实际成本之和
减去基线成本之和最大。不能跨越缺失批次，区间内允许有节省。

仅当最大差额为正时返回 (起始批下标, 结束批下标, 超支额)，两个
下标都包含在内。差额相同选更短的区间，再选起始批更早的区间。
没有符合条件的超支区间返回 None。保证 1 <= minimum <= maximum。
要求线性时间，额外空间 O(maximum)，无需完成 LAB-496。

提示　类比 Java 的 ArrayDeque。固定结束位置时，哪些前缀和有资格
作为区间左侧的扣除项？想想相同前缀和值应该优先保留哪个位置。
复盘　如果把缺失批次填成零，对告警区间有什么影响？
"""

from collections.abc import Iterable

HOOK = "find_receipt_overrun"
Row = tuple[int, int, int, int]


def solve(rows: Iterable[Row], minimum: int, maximum: int) -> tuple[int, int, int] | None:
    raise NotImplementedError("TODO LAB-497")


def check():
    def stream(deltas, start=10):
        return ((i, 2, 20 + delta, 20) for i, delta in enumerate(deltas, start))

    assert solve(iter(()), 1, 4) is None
    assert solve(stream((9,)), 2, 3) is None
    assert solve(stream((-1, 0, -2)), 1, 2) is None
    assert solve(stream((4, -2, 5, -9, 6)), 2, 3) == (10, 12, 7)
    assert solve(stream((4, -2, 5, -9, 6)), 2, 2) == (11, 12, 3)
    assert solve(stream((0, 5, -8, 5)), 1, 4) == (11, 11, 5)
    assert solve(stream((2, 3, -7, 5)), 1, 3) == (13, 13, 5)
    assert solve(stream((2, 2, 3, 4)), 1, 2) == (12, 13, 7)
    gap = (*stream((1, 8)), *stream((9, -1), 10**12))
    assert solve(iter(gap), 2, 4) == (10, 11, 9)
    assert solve(iter(gap), 3, 4) is None
    assert solve(stream((1 for _ in range(20000))), 2, 10000) == (10, 10009, 10000)
