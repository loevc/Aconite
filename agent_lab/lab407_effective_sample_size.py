"""LAB-407 三个独立请求，权重集中程度相同吗？

采集器可能重复投递。同一 trace_id 的副本内容一致，只计一次。
入样概率已验证，在 (0, 1] 内。每个请求的权重 w 是其入样概率的倒数。
本题使用 Kish 有效样本量衡量权重集中程度，定义为 (Σw)² / Σ(w²)。
返回精确的 Fraction，空输入返回 None。期望时间 O(n)，不依赖其他题。

提示　类比 Java Stream 中的分组聚合。想清楚按哪个键去重，
以及平方发生在聚合前还是聚合后。两个权重相同的请求可能有不同编号。
自查　非空时结果应介于 1 和独立请求数之间，所有权重等比例放大不改变结果。
复盘　slow 标签全部反转时，这个指标会变化吗？它能反映标签错误吗？
"""

from fractions import Fraction

from .trace_sampling import SampledCall

HOOK = "effective_sample_size"


def solve(rows: tuple[SampledCall, ...]) -> Fraction | None:
    raise NotImplementedError("TODO LAB-407")


def check():
    a = SampledCall("a", True, Fraction(1))
    b = SampledCall("b", False, Fraction(1))
    c = SampledCall("c", True, Fraction(2, 3))
    d = SampledCall("d", False, Fraction(1, 2))
    e = SampledCall("e", False, Fraction(1, 3))
    n = 10**20
    rare = SampledCall("rare", False, Fraction(1, n))
    assert solve(()) is None
    for rows, expected in (
        ((a, a), Fraction(1)),
        ((b, a, b), Fraction(2)),
        ((a, c, a), Fraction(25, 13)),
        ((e, d), Fraction(25, 13)),
        ((c, b, a, c), Fraction(49, 17)),
        ((rare, a), Fraction((n + 1) ** 2, n ** 2 + 1)),
    ):
        result = solve(rows)
        assert isinstance(result, Fraction) and result == expected, rows
