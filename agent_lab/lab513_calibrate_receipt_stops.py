"""LAB-513 给每次检查设定累计误报预算，如何逐步选出告警门槛？

每次独立回放的超限概率为 risk。schedule 是预先约定的 (累计回放数 n,
截至该点的累计误报预算) 元组。n 严格递增，范围 1 至 200，预算
非递减。risk 和预算都是 [0, 1] 内的 Fraction。

按时间依次固定门槛，不修改已选门槛。每个检查点从 1 至 n+1 中选择
最小整数 k，使截至当前至少告警一次的概率不超过当前预算，允许相等。
只有先前未告警且累计超限次数至少为 k 的路径才会在此处首次告警。
k=n+1 表示本次不告警。即便没有剩余预算，也要按最小门槛规则选择。

返回按时间排列的 (n, k, 实际累计误报概率) 元组序列。概率使用
Fraction，不能枚举全部路径。无需完成 LAB-512。

提示　类比 Go 限流器的累计额度。扣除的是已用概率，前面未用完的
额度还能留到后面。注意区分无条件概率和存活路径中的条件概率。
复盘　为什么预算没有增加，下一次检查仍可能触发新的告警？
"""

from fractions import Fraction

HOOK = "calibrate_receipt_stops"


def solve(risk: Fraction, schedule: tuple[tuple[int, Fraction], ...]
          ) -> tuple[tuple[int, int, Fraction], ...]:
    raise NotImplementedError("TODO LAB-513")


def check():
    f = Fraction
    half, quarter = f(1, 2), f(1, 4)
    assert solve(half, ()) == ()
    plan = ((2, f(1, 8)), (3, quarter), (5, quarter))
    assert solve(half, plan) == ((2, 3, f(0)), (3, 3, f(1, 8)), (5, 4, f(7, 32)))
    assert solve(half, ((2, quarter), (5, quarter))) == ((2, 2, quarter), (5, 5, quarter))
    assert solve(f(0), plan) == ((2, 1, f(0)), (3, 1, f(0)), (5, 1, f(0)))
    assert solve(f(1), ((1, half), (2, f(1)), (3, f(1)))) == (
        (1, 2, f(0)), (2, 1, f(1)), (3, 1, f(1)))
    tiny = f(1, 2**200)
    result = solve(half, ((200, tiny),))
    assert result == ((200, 200, tiny),) and isinstance(result[0][2], Fraction)
    assert solve(half, ((200, tiny / 2),)) == ((200, 201, f(0)),)
