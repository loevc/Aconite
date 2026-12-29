"""LAB-409 同一实例的采样开关怎样影响告警？

rows 每项为 (实例编号, 轨迹)，轨迹已去重。每条记录给出合法闭区间
0 < low <= high <= 1。同一实例在整个窗口内只能选一个入样概率 p，
它必须满足该实例的每条记录。不同实例可独立选取。每条轨迹权重为 1/p。

只要加权慢请求占比 >= threshold 就触发告警，阈值保证在 [0, 1] 内。
空输入返回 "no_data"。任一实例无共同概率返回 "conflict"，即便阈值为零。
其余情况按所有可行配置都触发、都不触发、有时触发，分别返回
"always"、"never"、"mixed"。使用精确分数，期望 O(n) 次运算，
不能枚举实例配置组合。本题独立于 LAB-408。

提示　类比 Java 按实例分组统计。分母为正，可以把阈值比较改写为
一个差值与零的比较。想想同一实例的慢、快请求对差值有什么共同因子。
复盘　若在分组前就让慢、快请求分别选最有利的概率，会产生什么假象？
"""

from fractions import Fraction

from .trace_sampling import SamplingRange

HOOK = "classify_shared_sampling"


def solve(rows: tuple[tuple[str, SamplingRange], ...], threshold: Fraction) -> str:
    raise NotImplementedError("TODO LAB-409")


def check():
    half = Fraction(1, 2)
    slow = SamplingRange("s", True, Fraction(1, 4), half)
    fast = SamplingRange("f", False, half, Fraction(1))
    extra = SamplingRange("x", False, Fraction(1), Fraction(1))
    same = (("a", slow), ("a", fast))
    split = (("a", slow), ("b", fast))
    assert solve((), half) == "no_data"
    assert solve(same, half) == "always"
    assert solve(same, half + Fraction(1, 10**20)) == "never"
    assert solve(split, Fraction(4, 5)) == "mixed"
    assert solve(split, half) == "always"
    assert solve((("b", extra), *same), Fraction(2, 5)) == "always"
    assert solve((*same, ("b", extra)), Fraction(3, 7)) == "never"
    assert solve((*same, ("a", extra)), Fraction(0)) == "conflict"
    assert solve((("a", slow),), Fraction(1)) == "always"
    assert solve((("b", fast),), Fraction(0)) == "always"
