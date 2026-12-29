"""LAB-406 哪条轨迹最能左右慢请求占比？

每条轨迹的权重是入样概率的倒数，慢请求占比为慢请求权重和除以总权重。
上游保证概率合法、同一 trace_id 的所有副本一致。每个编号只计一次。
分别假设一个编号的所有副本失效，其他编号不变。找出去掉后与原占比
绝对差最大的编号，平局选字典序最小者。即使变化为零也按此规则选择。
返回 (编号, 去掉后的占比, 绝对差)，两个数都用 Fraction 精确表示。
独立编号少于两个返回 None。期望 O(n) 时间，允许 O(n) 空间。

提示　类比 Java 服务做增量聚合。先考虑哪些统计量可以跨假设复用，
避免对每个编号都重新扫描全部记录。本题独立于 LAB-405。
复盘　影响最大是否代表数据错误？删掉这条记录再汇报会带来什么风险？
"""

from fractions import Fraction

from .trace_sampling import SampledCall

HOOK = "most_influential_call"


def solve(rows: tuple[SampledCall, ...]) -> tuple[str, Fraction, Fraction] | None:
    raise NotImplementedError("TODO LAB-406")


def check():
    a = SampledCall("a", True, Fraction(1))
    b = SampledCall("b", False, Fraction(1))
    c = SampledCall("c", True, Fraction(1, 6))
    d = SampledCall("d", False, Fraction(1, 2))
    e = SampledCall("e", True, Fraction(1, 5))
    assert solve(()) is None
    assert solve((a, a)) is None
    for rows, expected in (
        ((b, a), ("a", Fraction(0), Fraction(1, 2))),
        ((c, a), ("a", Fraction(1), Fraction(0))),
        ((d, b), ("b", Fraction(0), Fraction(0))),
        ((c, a, b, b), ("c", Fraction(1, 2), Fraction(3, 8))),
        ((c, e, b, a), ("b", Fraction(1), Fraction(1, 13))),
        ((a, d, d), ("d", Fraction(1), Fraction(2, 3))),
        ((c, d, b), ("c", Fraction(0), Fraction(2, 3))),
    ):
        result = solve(rows)
        assert result == expected and all(isinstance(x, Fraction) for x in result[1:])
