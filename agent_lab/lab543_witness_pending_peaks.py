"""LAB-543 复核预算耗尽后，怎样证明现有证据仍不足以判断报告？

total 为正整数总权重，hit 为已确认的命中权重。weights 按计划顺序
记录剩余组合的正整数权重。0 <= hit <= hit + sum(weights) <= total
<= 20000，最多 500 项。claim 是 [0, 1] 内的精确分数。无需完成 LAB-542。

用布尔元组描述一种假设，每位对应一项，True 表示该项全部命中，
False 表示全部未命中。所有项可独立取值。若最终命中权重除以 total
恰好等于 claim，假设支持报告，否则反驳报告。

只有两类假设都存在时才返回 (支持假设, 反驳假设)，否则返回 None。
两类各取按计划顺序字典序最小的布尔元组，False 排在 True 前。
相同权重的组合仍按位置区分。只构造假设，不将它们写成实测结果。

提示　类比 Java BitSet，先记录每段后缀能凑出的权重，再判断当前位
选 False 是否还允许后续满足目标。不要枚举全部布尔元组。
复盘　为什么找到一种能凑出目标的方案，仍不足以把报告标成已确认？
"""

from fractions import Fraction

HOOK = "witness_pending_peaks"
Scenario = tuple[bool, ...]


def solve(
    total: int, hit: int, weights: tuple[int, ...], claim: Fraction,
) -> tuple[Scenario, Scenario] | None:
    raise NotImplementedError("TODO LAB-543")


def check():
    f = Fraction
    assert solve(12, 5, (), f(5, 12)) is None
    assert solve(12, 5, (), f(1, 2)) is None
    assert solve(12, 0, (5, 4, 3), f(1, 2)) is None
    assert solve(12, 0, (5, 4, 3), f(1, 7)) is None
    assert solve(12, 5, (4, 3), f(1, 3)) is None
    assert solve(12, 5, (4, 3), f(5, 12)) == ((False, False), (False, True))
    assert solve(12, 5, (4, 3), f(3, 4)) == ((True, False), (False, False))
    assert solve(10, 2, (4, 2, 2), f(3, 5)) == ((False, True, True), (False,) * 3)
    assert solve(10, 2, (4, 2, 2), f(1)) == ((True,) * 3, (False,) * 3)
    result = solve(500, 0, (1,) * 500, f(1, 2))
    assert result == ((False,) * 250 + (True,) * 250, (False,) * 500)
    assert all(type(bit) is bool for scenario in result for bit in scenario)
