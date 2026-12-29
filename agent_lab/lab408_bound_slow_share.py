"""LAB-408 采样配置缺失时，慢请求占比估计能变化多大？

rows 是同一窗口内已去重的轨迹。每条轨迹的入样概率 p 在闭区间
[low, high] 中，各轨迹可以独立取值。上下限都是 Fraction，必须满足
0 < low <= high <= 1，否则抛 ValueError。空输入返回 None。

轨迹权重是 1/p，加权慢请求占比为慢请求权重和除以全部权重和。
固定这些轨迹及其标签，返回所有允许配置下该估计的 (最小值, 最大值)。
两端必须可达到，均使用 Fraction。要求 O(n) 次算术运算、常量个累加器。
本题可独立完成，无需调用 LAB-405。

提示　像排查 Go 服务的灰度配置一样，每次只改一条记录的概率。
慢请求的权重同时出现在分子和分母中。普通请求也有这个性质吗？
复盘　若同一实例的所有轨迹共享一个采样开关，原来的两端还一定可达吗？
"""

from fractions import Fraction

from .trace_sampling import SamplingRange

HOOK = "bound_slow_share"


def solve(rows: tuple[SamplingRange, ...]) -> tuple[Fraction, Fraction] | None:
    raise NotImplementedError("TODO LAB-408")


def check():
    slow = SamplingRange("a", True, Fraction(1, 4), Fraction(1, 2))
    fast = SamplingRange("b", False, Fraction(1, 3), Fraction(1))
    fixed = SamplingRange("c", True, Fraction(1), Fraction(1))
    n = 10**20
    rare = SamplingRange("d", False, Fraction(1, n), Fraction(1, n))
    assert solve(()) is None
    for rows, expected in (
        ((slow, fixed), (Fraction(1), Fraction(1))),
        ((fast,), (Fraction(0), Fraction(0))),
        ((slow, fast), (Fraction(2, 5), Fraction(4, 5))),
        ((fast, fixed, slow), (Fraction(1, 2), Fraction(5, 6))),
        ((fixed, rare), (Fraction(1, n + 1), Fraction(1, n + 1))),
    ):
        result = solve(rows)
        assert result == expected and all(isinstance(x, Fraction) for x in result), rows
    for low, high in ((0, 1), (-1, 1), (1, 2), (1, Fraction(1, 2))):
        try:
            solve((slow, SamplingRange("bad", True, Fraction(low), Fraction(high))))
        except ValueError:
            continue
        raise AssertionError("即使全是慢请求也要检查每个概率区间")
