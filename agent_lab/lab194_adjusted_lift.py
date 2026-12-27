"""LAB-194 用统一的工单构成比较新旧计划。

weights 非空，给出各目标难度的正整数权重，不要求总和为 1。
只比较目标难度，任一目标难度下 old 或 new 缺失或分母小于 minimum 就返回 None。
minimum 为正，已有计数均合法。每个难度的差值为新成功率减旧成功率。
返回 Lift，overall 为按目标权重计算的差值加权平均，segments 按难度名称升序，
所有差值均使用 Fraction 精确计算。不要改变输入或用样本占比替代权重。

提示：把每种难度当作一个独立的 Java 分组聚合，再对齐两组业务流量的构成。
复盘：为什么简单工单更多的组，即使每个难度都退步，也可能拥有更高的总成功率？
"""

from fractions import Fraction

from .rollout import Count, Counts, Lift

HOOK = "adjusted_lift"


def solve(counts: Counts, weights: dict[str, int], minimum: int) -> Lift | None:
    raise NotImplementedError("TODO LAB-194")


def check():
    rows = {("b", "old"): Count(1, 2), ("b", "new"): Count(3, 4),
            ("a", "old"): Count(2, 3), ("a", "new"): Count(1, 3),
            ("extra", "new"): Count(0, 1)}
    weights = {"b": 2, "a": 1}
    result = solve(rows, weights, 2)
    assert result == Lift(Fraction(1, 18), (("a", Fraction(-1, 3)), ("b", Fraction(1, 4))))
    assert isinstance(result.overall, Fraction)
    assert all(isinstance(v, Fraction) for _, v in result.segments)
    assert solve(rows, weights, 3) is None
    assert solve(rows, {"extra": 1}, 1) is None
    assert solve({}, weights, 1) is None
    assert solve(rows, {"b": 10}, 2) == Lift(Fraction(1, 4), (("b", Fraction(1, 4)),))
