"""LAB-539 一整类关闭时刻都没上报，怎样找到第一条该补算的组合？

axes 是取样前独立保存的计划，每页对应一个非空、严格递增的
代表时刻元组。计划覆盖各页代表的笛卡尔积。seen 是乱序的一次性
已收组合流，每条按页面顺序给出代表时刻，不含统计值。
零页时仍计划一个空组合。无需完成 LAB-538。

返回字典序最小的缺失组合。全部收到才返回 None。维数不符、
使用计划外代表或重复上报均抛 ValueError，即使已经收到全套组合
也要检查后续输入。不能枚举整个计划，组合数可超过 10**30。
空间只随计划各轴长度之和及已收记录数增长。

提示　类比 Go 的多维数组下标，按混合进制给组合编号，最后一轴
变化最快。怎样从缺失编号还原出实际时刻？复盘　为什么不能用
本批已收记录中出现的时刻代替独立保存的计划？
"""

from collections.abc import Iterable

HOOK = "find_receipt_gap"
Point = tuple[int, ...]


def solve(axes: tuple[Point, ...], seen: Iterable[Point]) -> Point | None:
    raise NotImplementedError("TODO LAB-539")


def check():
    axes = ((1, 3), (5, 7, 11))
    rows = ((1, 5), (1, 7), (1, 11), (3, 5), (3, 7), (3, 11))
    assert solve(axes, reversed(rows)) is None
    assert solve(axes, iter(rows[3:])) == (1, 5)
    assert solve(axes, reversed(rows[:3])) == (3, 5)
    assert solve(axes, iter(rows[::2])) == (1, 7)
    assert solve(axes, reversed(rows[:-1])) == (3, 11)
    assert solve((), iter(())) == ()
    assert solve((), iter(((),))) is None
    for bad in ((1,), (1, 5, 7), (2, 5), (1, 6), (3, 11)):
        try:
            solve(axes, iter(rows + (bad,)))
        except ValueError:
            continue
        raise AssertionError(f"不能忽略异常尾项 {bad}")
    large = ((0, 9),) * 120
    first = (0,) * 120
    assert solve(large, iter((first,))) == first[:-1] + (9,)
