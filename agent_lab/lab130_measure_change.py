"""LAB-130 · 区分百分点与相对变化率。

before、after 是 0 至 100 的整数百分数。返回 Change，points 为带符号
的百分点变化，relative_tenths 为相对于 before 的变化率，以 0.1% 为单位
返回带符号整数。仅在最后一步取最近整数，恰好一半时向远离 0 方向取整。
before 为零时相对变化没有定义，即使 after 也是零也用 None。
提示　类比 Java BigDecimal 的 HALF_UP，留意 Python round 的平局规则。
复盘　两个指标的数值偶然相等时，能省略单位吗？
"""

from .comparison import Change

HOOK = "measure_change"


def solve(before: int, after: int) -> Change:
    raise NotImplementedError("TODO LAB-130")


def check():
    for before, after, expected in (
        (20, 35, Change(15, 750)), (35, 20, Change(-15, -429)),
        (16, 17, Change(1, 63)), (16, 15, Change(-1, -63)),
        (3, 4, Change(1, 333)), (0, 0, Change(0, None)), (0, 50, Change(50, None)),
        (50, 50, Change(0, 0)), (1, 100, Change(99, 99000)), (100, 0, Change(-100, -1000)),
    ):
        result = solve(before, after)
        assert result == expected, f"{before}% 到 {after}% 应为 {expected}"
        assert type(result.points) is int
        assert result.relative_tenths is None or type(result.relative_tenths) is int
