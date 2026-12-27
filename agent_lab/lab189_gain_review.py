"""LAB-189 这些历史请求足以支持切换计划吗？

每组 (count, gain) 代表 count 次有同样日志的请求，count 为正整数。
不同请求的隐藏状态可以分别取值，每次的增益端点都能达到。求整批每请求平均增益
的最紧上下界，用 Fraction 返回。空样本抛 ValueError，不能当作收益为零。
若所有可能的均值都严格高于 threshold，建议 switch。若没有可能严格超过，
建议 keep。其余建议 inspect，表示还需要观测。返回 Review，不实际切换。

提示：回看 SQL GROUP BY 之后再求平均的陷阱。每行代表多少请求？
复盘：这里的范围描述缺失记录带来的不确定性，它能保证未来一周的表现吗？
"""

from fractions import Fraction

from .partial_logs import Gain, Review

HOOK = "gain_review"


def solve(groups: tuple[tuple[int, Gain], ...], threshold: Fraction) -> Review:
    raise NotImplementedError("TODO LAB-189")


def check():
    empty = frozenset()
    spread = Gain(-1, 2, empty, frozenset("a"))
    fixed = Gain(3, 3, empty, empty)
    rows = ((4, spread), (1, fixed))
    low, high = Fraction(-1, 5), Fraction(11, 5)
    result = solve(rows, low)
    assert isinstance(result.low, Fraction) and isinstance(result.high, Fraction)
    assert result == Review(low, high, "inspect")
    assert solve(rows[::-1], high) == Review(low, high, "keep")
    assert solve(rows, low - Fraction(1, 10**20)) == Review(low, high, "switch")
    assert solve(((1, fixed),), Fraction(3)) == Review(Fraction(3), Fraction(3), "keep")
    try:
        solve((), Fraction(0))
    except ValueError:
        pass
    else:
        raise AssertionError("空样本不能生成建议")
