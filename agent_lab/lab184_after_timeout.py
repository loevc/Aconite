"""LAB-184 首选超时后，备用工具还有多大机会成功？

World 表示一次请求期间固定不变的工具可用集合，weight 为正整数频数。
每个工具在线必成功，离线必超时。missed 中所有工具均已超时，其余尚未观测。
求在这些观测下 name 在线的条件概率，返回精确 Fraction。
若没有任何符合观测的记录，返回 None。空表也如此。工具名均合法。
相同可用集合可能分成多行，每行都计入。输入只读。

提示：类比 SQL 分组统计。先想清楚分母是哪一批请求，再决定怎样处理频数。
复盘：两个服务都依赖同一网关时，单独的健康率能说明切换有效吗？
"""

from fractions import Fraction

from .shared_outages import World

HOOK = "after_timeout"


def solve(worlds: tuple[World, ...], missed: frozenset[str], name: str) -> Fraction | None:
    raise NotImplementedError("TODO LAB-184")


def check():
    a, b, empty = frozenset("a"), frozenset("b"), frozenset()
    rows = (World(3, a), World(1, b), World(2, b), World(2, empty))
    assert solve(rows, empty, "a") == Fraction(3, 8)
    result = solve(rows, a, "b")
    assert isinstance(result, Fraction) and result == Fraction(3, 5)
    assert solve(rows, a | b, "c") == Fraction(0)
    assert solve(rows[:-1], a | b, "c") is None
    assert solve(rows[:-1], b, "a") == Fraction(1)
    assert solve((), empty, "b") is None
