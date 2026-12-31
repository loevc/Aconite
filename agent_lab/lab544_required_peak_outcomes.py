"""LAB-544 如果报告的精确概率成立，哪些未查组合的结果就已经被限定？

total 为正整数总权重，hit 为已确认的命中权重，weights 按计划顺序
列出至多 500 项未查组合的正整数权重。输入满足
0 <= hit <= hit + sum(weights) <= total <= 20000。每项可独立选择
全部命中或全部未命中。claim 是 [0, 1] 内的精确分数。无需完成 LAB-543。

考虑最终命中权重除以 total 恰好等于 claim 的所有假设。若不存在，
返回 None。否则按原顺序返回元组，每项在所有这些假设中都命中
记 True，都未命中记 False，两种情况都存在记 None。同权重仍按
位置区分。没有未查项且报告成立时返回 ()。这些都是条件推论，
不能写入实测记录。

提示　类比 Java BitSet，分别保存每个位置之前和之后的可达权重。
能否反向表示其中一侧，让凑成指定总和的两个位置对齐？避免枚举
全部假设或为每一项重算整份计划。
复盘　若某项取值未定，是否意味着它与其他未定项可以任意搭配？
"""

from fractions import Fraction

HOOK = "required_peak_outcomes"


def solve(
    total: int, hit: int, weights: tuple[int, ...], claim: Fraction,
) -> tuple[bool | None, ...] | None:
    raise NotImplementedError("TODO LAB-544")


def check():
    f = Fraction
    assert solve(12, 5, (), f(5, 12)) == ()
    assert solve(12, 5, (), f(1, 2)) is None
    assert solve(12, 5, (4, 3), f(1, 3)) is None
    assert solve(12, 5, (4, 3), f(1, 2)) is None
    assert solve(12, 0, (5, 4, 3), f(1, 7)) is None
    assert solve(12, 5, (4, 3), f(5, 12)) == (False, False)
    assert solve(12, 5, (4, 3), f(1)) == (True, True)
    assert solve(12, 5, (4, 3), f(3, 4)) == (True, False)
    assert solve(16, 0, (7, 4, 2, 2, 1), f(11, 16)) == (True, None, None, None, False)
    assert solve(20, 3, (1, 2, 7, 2, 4), f(7, 10)) == (False, None, True, None, None)
    assert solve(500, 0, (1,) * 500, f(1, 2)) == (None,) * 500
