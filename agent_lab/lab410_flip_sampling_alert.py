"""LAB-410 最少改变几个实例的采样配置，告警判断就会翻转？

rows 为已去重的 (实例编号, 轨迹)。每个实例只能选择一个满足该实例
全部轨迹闭区间的入样概率 p，各实例独立。current 为当前实例到概率的
完整映射，保证可行且 0 < p <= 1。所有区间合法，阈值在 [0, 1]。
每条轨迹权重为 1/p。慢请求权重和占总权重的比例 >= 阈值时触发告警。

返回假设变更的 (实例编号, 新概率) 元组，使告警状态翻转，实例数最少。
空样本或无法翻转返回 None。不要修改输入。为使答案可复现，按以下规则选取。
定义差额为慢请求权重和减去阈值乘以总权重。每个实例在可行范围内选取
使差额向目标方向移动最多的概率，忽略无贡献的实例。按有利的差额变化量
从大到小排列，平局按实例编号字典序升序。只返回足够翻转的最短前缀。
使用 Fraction 精确计算。n 条轨迹、k 个实例，要求 O(n + k log k) 次运算。

提示　像 Go 服务按实例汇总指标一样，先考虑同一实例的共同作用。
复盘　为什么按占比变化量排序可能出错？触发与解除对等号的要求有何不同？
"""

from fractions import Fraction

from .trace_sampling import SamplingRange

HOOK = "flip_sampling_alert"


def solve(rows: tuple[tuple[str, SamplingRange], ...], threshold: Fraction,
          current: dict[str, Fraction]) -> tuple[tuple[str, Fraction], ...] | None:
    raise NotImplementedError("TODO LAB-410")


def check():
    one, half, third = Fraction(1), Fraction(1, 2), Fraction(1, 3)
    a = ("a", SamplingRange("s1", True, half, one))
    b = ("b", SamplingRange("s2", True, third, one))
    c = ("c", SamplingRange("f1", False, Fraction(1, 4), Fraction(1, 4)))
    base = {"a": one, "b": one, "c": Fraction(1, 4)}
    assert solve((), half, {}) is None
    assert solve((a, c), half, {"a": one, "c": Fraction(1, 4)}) is None
    assert solve((a, b, c), half, base) == (("b", third),)
    assert base == {"a": one, "b": one, "c": Fraction(1, 4)}
    assert solve((c, b, a), half, {**base, "a": half, "b": third}) == (("b", one),)
    # 同一实例的两条记录只允许一个共同概率。
    paired = (a, ("a", SamplingRange("f2", False, half, half)))
    assert solve(paired, half, {"a": half}) is None
    fast = ("z", SamplingRange("f3", False, third, one))
    assert solve((a, fast), half, {"a": one, "z": third}) == (("z", one),)
    assert solve((fast, a), half, {"a": half, "z": half}) == (("a", one),)
    # 单独减小慢请求权重只会落到等号，告警仍然成立。
    assert solve((a, fast), half, {"a": half, "z": one}) == (("z", third),)
    limited = ("z", SamplingRange("f4", False, half, one))
    assert solve((a, limited), half, {"a": half, "z": one}) == (("a", one), ("z", half))
    assert solve((a, fast), Fraction(0), {"a": one, "z": one}) is None
