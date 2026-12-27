"""LAB-182 在报告发出前排好串行补查的顺序。

至多六个名字唯一的工具。bounds 给出各自的启动闭区间，None 表示不可用。
每种至多一次，只有前面全部超时才启动下一种。超时占满 slowest 毫秒，
结束时可立即启动下一个。按选定顺序每次尽早启动，允许等待。所有尝试总费用不得超过 budget。

独立成功率 success 是 0..100 的整数百分数，费用为正，实际启动就扣费。
从所有可行顺序（含空）中先最大化至少一次成功的概率，再最小化期望费用，
再最小化工具数，最后取工具名序列字典序最小者。返回 Slot 元组。
提示：用 fractions.Fraction 精确比较。费用乘的是轮到该工具的概率。
复盘：类比 Java 的备用服务，为什么平均花费不超预算仍可能导致最后一次无法执行？
"""

from dataclasses import replace

from .timed_refresh import DIRECT, MIRROR, RELAY, Route, Slot

HOOK = "fallback_plan"


def solve(routes: tuple[Route, ...], bounds: dict[str, tuple[int, int] | None],
          budget: int) -> tuple[Slot, ...]:
    raise NotImplementedError("TODO LAB-182")


def check():
    routes = (DIRECT, RELAY, MIRROR)
    spans = {"direct": (116, 123), "relay": (120, 126), "mirror": (124, 128)}
    assert solve(routes, spans, 0) == ()
    assert solve(routes, spans, 3) == (Slot("mirror", 124), Slot("relay", 126))
    assert solve(routes, spans, 5) == (Slot("direct", 116), Slot("relay", 123))
    assert solve(routes, dict(spans, direct=None, relay=None), 5) == (Slot("mirror", 124),)
    a = replace(MIRROR, name="a")
    b = replace(a, name="b")
    assert solve((b, a), {"a": (1, 1), "b": (1, 1)}, 2) == (Slot("a", 1),)
    assert solve((replace(a, success=0),), {"a": (1, 2)}, 1) == ()
    assert solve((replace(a, success=100), b), {"a": (1, 1), "b": (3, 3)}, 2) == (Slot("a", 1),)
