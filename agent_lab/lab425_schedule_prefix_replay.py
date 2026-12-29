"""LAB-425 补读完成后，如何分轮并行回放上下文？

start 和 end 分别是各流已经应用、计划应用到的前缀长度。两者键相同，
0 <= start[s] <= end[s]。起点已满足依赖，终点可能缺少上游记录。
Dependency(stream, position, source, required) 要求回放 stream 的第
position 条前，另一条流 source 已应用前 required 条。流名已登记，
边仅跨流，位置为正，允许重复、乱序。忽略终点之后的事件。

每轮开始时冻结各流可见进度。同一流内部按顺序尽量多处理连续事件，
遇到首个跨流依赖未满足的事件就停，不能跳过它。不同流在轮末才互相
看见新进度。每轮返回按流名字典序排列的 (流名, 首位置, 末位置) 元组，
两端都包含，不列出未前进的流。返回所有轮组成的元组。

起点即终点返回 ()。若仍有任务但整轮都不能前进，返回 None，不能交付
部分计划。不得修改输入。本题独立于 LAB-421，流和依赖各不超过 300，
位置可达 10**15，不能逐事件展开。

提示　类比 Java 多线程分阶段计算。将本轮读的快照和下一轮写的进度分开。
复盘　若直接更新正在遍历的字典，为什么改变流的遍历顺序可能改变结果？
"""

from .context_checkpoint import Dependency

HOOK = "schedule_prefix_replay"
Span = tuple[str, int, int]


def solve(start: dict[str, int], end: dict[str, int],
          edges: tuple[Dependency, ...]) -> tuple[tuple[Span, ...], ...] | None:
    raise NotImplementedError("TODO LAB-425")


def check():
    n = 10**15
    start = {"c": 0, "b": 1, "a": 0}
    end = {"a": n, "b": 4, "c": 2}
    edges = (Dependency("c", 2, "b", 4), Dependency("b", 3, "a", n),
             Dependency("a", n, "c", 1), Dependency("b", 3, "c", 1),
             Dependency("c", 3, "b", 5))
    expected = ((("a", 1, n - 1), ("b", 2, 2), ("c", 1, 1)),
                (("a", n, n),), (("b", 3, 4),), (("c", 2, 2),))
    assert solve(start, end, edges) == expected
    assert solve(dict(sorted(start.items())), end, edges[::-1] + edges) == expected
    assert solve(start, start.copy(), edges) == ()
    assert solve(start, {**end, "a": n - 1}, edges) is None
    assert solve({"a": 0}, {"a": n}, ()) == ((("a", 1, n),),)
    assert start == {"c": 0, "b": 1, "a": 0} and end == {"a": n, "b": 4, "c": 2}
