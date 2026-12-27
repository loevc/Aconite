"""LAB-96 · 检查预测概率与实际发生率是否一致。

rows 每项为合法的 storage 概率和实际标签。把 [0, 1] 等分成 size 个区间，
从 0 编号，左闭右开，最后一个包含 1。每个非空组返回 Bin，依次为编号、
工单数、平均预测概率和实际 storage 占比。后两项均为 Fraction。
结果为按编号升序的元组，跳过空组。size 非正时抛 ValueError，即使没有数据。
提示　类比 Java 的分组聚合。想想恰好落在区间边界的分数，避免浮点舍入。
复盘　两个分组的偏差方向相反时，为什么只看全局平均值会误判？
"""

from fractions import Fraction

from .calibration import Bin

HOOK = "buckets"


def solve(rows: tuple[tuple[Fraction, bool], ...], size: int) -> tuple[Bin, ...]:
    raise NotImplementedError("TODO LAB-96")


def check():
    f = Fraction
    rows = ((f(1), True), (f(1, 2), False), (f(0), False), (f(3, 4), False))
    bins = solve(rows, 4)
    assert bins == (Bin(0, 1, f(0), f(0)), Bin(2, 1, f(1, 2), f(0)),
                    Bin(3, 2, f(7, 8), f(1, 2))), "边界归属、空组与顺序"
    assert all(isinstance(b.predicted, Fraction) and isinstance(b.observed, Fraction) for b in bins)
    assert solve(rows, 1) == (Bin(0, 4, f(9, 16), f(1, 4)),)
    assert solve(((f(1, 3), True),), 3) == (Bin(1, 1, f(1, 3), f(1)),)
    assert solve((), 2) == ()
    for size in (0, -1):
        try:
            solve((), size)
        except ValueError:
            continue
        raise AssertionError("分组数必须为正")
