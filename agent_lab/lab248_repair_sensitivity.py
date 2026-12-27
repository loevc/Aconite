"""LAB-248 如果少看一张工单，还会建议增加纠错预算吗？

tickets 来自 247，编号唯一。每张工单净收益为 published 减去 price 乘 requests。
price 是每次额外请求的非负 Fraction 成本。overall 是所有工单的等权平均净收益。
依次移除一张完整工单，计算其余工单的等权平均。worst 取这些平均中的最小值，
omitted 按编号字典序列出所有达到此最小值的被移除工单。只有 overall 和 worst
都严格为正时 robust 才为 True。少于两张工单抛 ValueError。计算保持 Fraction 精度。
输入只读，除结果排序外要求线性时间。这是敏感性分析，不提供统计显著性结论。

提示：类比 Go 批处理时保留汇总值，每次排除一项是否都要重新遍历？
复盘：最坏情形为零和为负分别意味着什么？继续采样时你会优先补哪类工单？
"""

from fractions import Fraction

from .repair_bench import Delta, Sensitivity

HOOK = "repair_sensitivity"


def solve(tickets: tuple[tuple[str, Delta], ...], price: Fraction) -> Sensitivity:
    raise NotImplementedError("TODO LAB-248")


def check():
    f = Fraction
    gain = Delta(f(1), f(1))
    flat = Delta(f(0), f(0))
    mixed = (("b", Delta(f(0), f(1))), ("a", gain), ("c", flat))
    result = solve(mixed, f(1, 4))
    assert result == Sensitivity(f(1, 6), f(-1, 8), ("a",), False)
    assert isinstance(result.overall, f) and isinstance(result.worst, f)
    wide = (("z", gain), ("a", gain), ("b", flat))
    assert solve(wide, f(1, 4)) == Sensitivity(f(1, 2), f(3, 8), ("a", "z"), True)
    assert solve(wide, f(1)) == Sensitivity(f(0), f(0), ("a", "b", "z"), False)
    assert solve((("a", gain), ("b", flat)), f(0)) == Sensitivity(f(1, 2), f(0), ("a",), False)
    assert solve((("a", Delta(f(0), f(-1))), ("b", gain)), f(1, 2)).robust is True
    for short in ((), wide[:1]):
        try:
            solve(short, f(0))
        except ValueError:
            continue
        raise AssertionError("留一评测需要至少两张工单")
