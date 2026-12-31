"""LAB-541 只能再补算少量峰值样本，怎样让概率区间尽量窄？

axes 按页面给出采样计划，每页为非空的 (代表时刻, 正整数权重)
元组序列，页内代表互异，顺序任意。组合按页面顺序取各页的一个
代表，权重为对应权重的乘积。零页只有空组合，权重为 1。
seen 是已确认组合的集合，所有组合均合法。无需完成 LAB-540。

每次补算费用相同。无论结果是否命中，概率区间宽度都会减少该
组合权重占总权重的比例。按权重降序返回至多 budget 个未确认
组合组成的元组，权重相同按代表时刻元组的字典序升序。预算为
非负整数，未确认组合不足时全部返回。只规划，不调用统计器。

组合数可超过 10**30，预算和已确认集合都很小。不要展开整个
笛卡尔积，也不要用浮点数比较权重。提示　类比 Java PriorityQueue，
每页先排好序。一个组合只在某一页向后移一位，优先级会变高吗？
复盘　最重组合已确认时，直接跳过它的所有后继会漏掉什么？
"""

HOOK = "rank_missing_peaks"
Axis = tuple[tuple[int, int], ...]
Point = tuple[int, ...]


def solve(axes: tuple[Axis, ...], seen: frozenset[Point], budget: int) -> tuple[Point, ...]:
    raise NotImplementedError("TODO LAB-541")


def check():
    empty = frozenset()
    assert solve((), empty, 1) == ((),)
    assert solve((), frozenset({()}), 1) == ()
    axes = (((9, 1), (3, 3), (1, 2)), ((7, 2), (5, 3)))
    order = ((3, 5), (1, 5), (3, 7), (1, 7), (9, 5), (9, 7))
    assert solve(axes, empty, 0) == ()
    assert solve(axes, empty, 9) == order
    assert solve(axes, frozenset(order[:3]), 2) == order[3:5]
    assert solve(axes, frozenset(order), 5) == ()
    assert solve(axes, frozenset({(1, 5), (1, 7)}), 3) == ((3, 5), (3, 7), (9, 5))
    n = 10**30
    assert solve((((1, n), (2, n + 1)),), empty, 1) == ((2,),)
    huge = (((2, 1), (1, 2)),) * 110
    first = (1,) * 110
    assert solve(huge, frozenset({first}), 2) == (first[:-1] + (2,), first[:-2] + (2, 1))
