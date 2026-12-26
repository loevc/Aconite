"""LAB-77 · 只为本次调用挑选可承受的报价。

每份 Quote 的 points 为一次请求最多占用的点数，ms 是预估耗时。仅保留同时
不超过 budget 和 remaining_ms 的报价。按耗时升序，其次按点数升序，同分保持
输入顺序。返回名称元组。候选名称唯一，所有数字非负。每次只会调用一台模型，
不要把候选的点数加起来，也不在这里扣款。
提示　类比 Go 的稳定排序。硬性上限和候选偏好分别会影响哪些结果？
复盘　若先后调用两个模型，为什么不能直接沿用第一次的候选列表？
"""

from .routing import Quote

HOOK = "shortlist"


def solve(quotes: tuple[Quote, ...], budget: int, remaining_ms: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-77")


def check():
    rows = (Quote("z", 5, 2), Quote("x", 1, 5), Quote("a", 5, 2), Quote("b", 4, 2))
    assert solve(rows, 5, 5) == ("b", "z", "a", "x"), "同分稳定"
    assert solve(rows, 5, 2) == ("b", "z", "a"), "候选独立比较"
    assert solve(rows, 4, 2) == ("b",)
    assert solve(rows, 3, 4) == ()
    assert solve((Quote("free", 0, 1),), 0, 1) == ("free",)
    assert solve((), 5, 5) == ()
