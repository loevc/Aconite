"""LAB-405 慢请求被优先采集，怎样估计总体慢请求占比？

同一时间窗内，每个 trace_id 代表一次订单请求。采集器在请求完成后
按已知概率 inclusion 保留整条轨迹。所有请求都有机会入样。
每行的入样概率是 Fraction，必须在 (0, 1]，否则抛 ValueError。
同一编号重复投递只计一次。慢请求标志或概率不一致时抛 ValueError。

用入样概率的倒数作为每个独立请求的权重。返回慢请求权重占总权重的
比例，使用 Fraction 精确计算，空输入返回 None。期望时间复杂度 O(n)。

提示　类比 Go 消费者按业务键去重。先想清楚普通请求被抽中一次，
在这个估计中相当于多少次请求。避免先转 float 再转回分数。
复盘　如果普通请求完全不采集，还能仅凭这些轨迹估计总体比例吗？
"""

from fractions import Fraction

from .trace_sampling import SampledCall

HOOK = "estimate_slow_share"


def solve(rows: tuple[SampledCall, ...]) -> Fraction | None:
    raise NotImplementedError("TODO LAB-405")


def check():
    a = SampledCall("a", True, Fraction(2, 3))
    b = SampledCall("b", False, Fraction(1, 4))
    c = SampledCall("c", True, Fraction(1, 2))
    assert solve(()) is None
    for rows, expected in (((a,), Fraction(1)), ((b,), Fraction(0)),
                           ((a, b), Fraction(3, 11)), ((b, a, b, c, a), Fraction(7, 15))):
        result = solve(rows)
        assert isinstance(result, Fraction) and result == expected
    for bad in (SampledCall("a", False, a.inclusion), SampledCall("a", True, Fraction(1)),
                SampledCall("z", False, Fraction(0)), SampledCall("z", True, Fraction(-1)),
                SampledCall("z", False, Fraction(5, 4))):
        try:
            solve((a, b, bad))
        except ValueError:
            continue
        raise AssertionError(f"应拒绝冲突或非法记录 {bad!r}")
