"""LAB-423 为无法恢复的目标找一条最短依赖链。

ceiling 给出每条流能取得的最大前缀长度，targets 给出需要恢复的前缀长度，
未指定的流初始需求为零。长度非负，流名均已登记，依赖位置为正整数。
输入是可信无环事件历史，边可重复。返回原始 edges 的零基下标元组。

从任一目标 (流名, 长度) 开始。若某条边的 stream 等于当前流，且
position 不超过当前长度，就可沿该边走到 (source, required)。
第一次到达长度超过该流上限的状态即构成阻断证据。取边数最少的链，
平局按完整下标元组的字典序取最小值。目标本身已越界时返回 ()，
所有目标都能恢复时返回 None。只解释一个缺口，不保证修好它就能恢复。

本题独立于 LAB-422。至多 500 条边，位置可达 10**15。不要展开事件
或枚举所有路径。提示　类比 Go 队列处理多源任务。相同流的两次需求
长度不同时，能继续追踪的依赖可能不同。如何保证跨目标的平局顺序？
"""

from .context_checkpoint import Dependency

HOOK = "explain_prefix_gap"


def solve(ceiling: dict[str, int], targets: dict[str, int],
          edges: tuple[Dependency, ...]) -> tuple[int, ...] | None:
    raise NotImplementedError("TODO LAB-423")


def check():
    n = 10**15
    cap = {"r": 4, "s": 2, "a": n, "t": 3}
    edges = (Dependency("r", 1, "a", 1), Dependency("s", 1, "a", n),
             Dependency("r", 2, "a", n), Dependency("a", n, "t", 4),
             Dependency("r", 4, "t", 9))
    assert solve(cap, {}, edges) is None
    assert solve(cap, {"r": 5, "t": 0}, edges) == ()
    assert solve(cap, {"r": 1}, edges) is None
    assert solve(cap, {"r": 2}, edges) == (2, 3)
    for targets in ({"r": 2, "s": 1}, {"s": 1, "r": 2}):
        assert solve(cap, targets, edges) == (1, 3)
    assert solve(cap, {"r": 4}, edges) == (4,)
    assert solve({**cap, "t": 4}, {"r": 3}, edges) is None
    tie = (Dependency("s", 1, "a", 2), Dependency("s", 1, "r", 1),
           Dependency("r", 1, "t", 5), Dependency("a", 2, "t", 4))
    assert solve(cap, {"s": 1}, tie + tie) == (0, 3)
