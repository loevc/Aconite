"""LAB-114 · 计算不同并发度各持续了多久。

parent 和 children 均为合法半开区间，children 只含直接子调用，完全位于
parent 内，输入可能乱序。返回字典，键为同时活跃的子调用数，值为该并发度
累计持续的整数毫秒。包括无活跃子调用的时段，只保留总时长大于零的项。
同刻结束和开始没有重叠，零时长调用不贡献时间。不得按每毫秒展开。
提示　类比 Java 监控里记录进行中请求数的变化，想清楚一次变化影响前段还是后段。
复盘　峰值并发度相同的两个任务，怎样判断哪个更长时间占满两个连接？
"""

from .latency import Span

HOOK = "concurrency"


def solve(parent: Span, children: tuple[Span, ...]) -> dict[int, int]:
    raise NotImplementedError("TODO LAB-114")


def check():
    root = Span("r", None, 3, 15)
    rows = (Span("b", "r", 6, 9), Span("a", "r", 4, 10), Span("c", "r", 9, 12),
            Span("d", "r", 7, 8), Span("e", "r", 7, 7))
    assert solve(root, rows) == {0: 4, 1: 4, 2: 3, 3: 1}, "相同时间点与嵌套"
    assert solve(root, rows[::-1]) == solve(root, rows)
    assert solve(root, ()) == {0: 12}
    assert solve(Span("z", None, 7, 7), ()) == {}
    assert solve(root, (Span("a", "r", 3, 9), Span("b", "r", 9, 15))) == {1: 12}
    assert solve(Span("r", None, 0, 10**12), (Span("a", "r", 1, 2),)) == {0: 10**12 - 1, 1: 1}
