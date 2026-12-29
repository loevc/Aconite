"""LAB-412 只读预算有限，先查哪些实例的采样配置？

rows 是 (实例编号, 已去重轨迹) 元组。每个实例共用一个入样概率 p，
须满足本实例所有记录的闭区间。各实例独立，保证交集非空、0 < p <= 1。
每条轨迹权重为 1/p。告警差额定义为慢请求权重和减去 threshold 乘以
总权重，阈值在 [0, 1]。差额宽度是所有可行配置下最大差额减最小差额。

costs 仅列出允许查询的实例及正整数成本，budget 是非负整数。
一次读取就能查明一个实例的精确概率。读取前一次性选定查询集合，
在预算内最大化消除的差额宽度。收益相同优先总成本低，再选按编号升序
排列后字典序最小的元组。返回该元组，无收益返回 ()。只规划，不执行读取。

用 Fraction 精确计算。假设预算较小，按预算做动态规划，不能枚举所有子集。
提示　类比 Go 服务按实例聚合监控指标。先想想同一实例上的慢、快请求
对差额的影响能否抵消。每个实例最多读取一次，注意更新预算状态的顺序。
复盘　宽度减少最多，是否保证拿到回执后一定能确定告警状态？
"""

from fractions import Fraction

from .trace_sampling import SamplingRange

HOOK = "plan_sampling_reads"


def solve(rows: tuple[tuple[str, SamplingRange], ...], threshold: Fraction,
          costs: dict[str, int], budget: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-412")


def check():
    one, half = Fraction(1), Fraction(1, 2)
    a = ("a", SamplingRange("s1", True, Fraction(1, 9), one))
    b = ("b", SamplingRange("s2", True, Fraction(1, 6), one))
    c = ("c", SamplingRange("f1", False, Fraction(1, 6), one))
    costs = {"c": 2, "b": 2, "a": 3}
    assert solve((), half, {}, 4) == ()
    assert solve((a, b, c), half, costs, 0) == ()
    assert solve((c, a, b), half, costs, 4) == ("b", "c")
    assert solve((c, b, a), half, costs, 2) == ("b",)
    assert solve((b, c), half, {"b": 2, "c": 1}, 2) == ("c",)
    assert solve((a, b, c), half, {"b": 2}, 8) == ("b",)
    assert solve((a, b, c), Fraction(0), costs, 8) == ("a", "b")
    assert solve((a, b, c), Fraction(1), costs, 8) == ("c",)
    paired = ("a", SamplingRange("f2", False, half, one))
    assert solve((a, paired), half, {"a": 1}, 1) == ()
    narrowed = ("a", SamplingRange("s3", True, half, one))
    assert solve((a, b, narrowed), half, {"a": 1, "b": 1}, 1) == ("b",)
