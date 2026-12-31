"""LAB-540 峰值样本还在补算，Agent 能先报告怎样的概率范围？

axes 按页面给出独立的采样计划，每页是非空的 (代表时刻, 权重)
元组序列。页内代表互异，权重是该类覆盖的正整数时刻数。假设各页
独立、原始时刻等概率。已知的组合权重由计划决定，与上报顺序无关。
零页仍有一个空组合，权重为 1。无需完成 LAB-539。

samples 是乱序一次性流，每项 (组合, 首次峰值时刻)。组合按页面
顺序给出代表。None 是已确认无影响的结果，也能作为 target。
每个未上报组合都可能命中或不命中 target，不加入其他先验。

返回迭代器，每收到一项立即产出目标概率的 (最小值, 最大值)，
均为 Fraction。不预读，不输出初始区间。遇到重复、维数错误或
计划外组合时，在该项抛 ValueError。禁止展开笛卡尔积。

提示　类比 Go 中的批处理进度，区分已命中、已排除和待确认的
工作量。复盘　若大权重组合更晚返回，只对已收样本归一化会怎样？
"""

from collections.abc import Iterable, Iterator
from fractions import Fraction

HOOK = "bound_partial_peaks"
Axis = tuple[tuple[int, int], ...]
Sample = tuple[tuple[int, ...], int | None]


def solve(
    axes: tuple[Axis, ...], samples: Iterable[Sample], target: int | None,
) -> Iterator[tuple[Fraction, Fraction]]:
    raise NotImplementedError("TODO LAB-540")


def check():
    axes = (((1, 2), (3, 1)), ((5, 2), (7, 1)))
    rows = (((1, 5), 0), ((3, 7), 2), ((1, 7), 6), ((3, 5), 2))
    f = Fraction
    assert list(solve(axes, iter(()), 2)) == []
    bounds = list(solve(axes, iter(rows), 2))
    assert bounds == [(0, f(5, 9)), (f(1, 9), f(5, 9)), (f(1, 9), f(1, 3)), (f(1, 3), f(1, 3))]
    assert all(isinstance(x, Fraction) for pair in bounds for x in pair)
    assert list(solve((), iter((((), None),)), None)) == [(1, 1)]
    assert list(solve((), iter((((), None),)), 0)) == [(0, 0)]
    large = (((0, 1), (1, 1)),) * 120
    assert next(solve(large, iter((((0,) * 120, None),)), None)) == (f(1, 2**120), 1)

    def source():
        yield rows[0]
        raise AssertionError("不得预读下一条样本")

    assert next(solve(axes, source(), 0)) == (f(4, 9), 1)
    for bad in (((1, 5), 2), ((1,), None), ((2, 5), 0), ((1, 5, 7), 0)):
        stream = solve(axes, iter((rows[0], bad)), 2)
        assert next(stream) == (0, f(5, 9))
        try:
            next(stream)
        except ValueError:
            continue
        raise AssertionError("应在错误样本到达时拒绝")
