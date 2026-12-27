"""LAB-115 · 找出决定报告最早完成时间的依赖链。

tasks 是合法的有向无环图，输入顺序任意，key 唯一，target 存在，ms 为正整数。
所有无依赖任务在时刻 0 开始；其他任务等全部直接前置完成后立刻开始。
并行资源充足。返回从无依赖任务到 target 的最长耗时路径，含两端的 key。
若多条路径耗时相同，选择完整路径元组字典序最小者。忽略与目标无关的任务。
提示　类比 Go 任务编排中的汇合点。等待多个并行结果和串行执行的耗时计算不同。
复盘　即使某个节点是最耗时的单次工具调用，它也一定在关键路径上吗？
"""

from .latency import Task

HOOK = "critical"


def solve(tasks: tuple[Task, ...], target: str) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-115")


def check():
    tasks = (Task("end", 1, ("b", "z")), Task("b", 4, ("c",)), Task("z", 2, ("a",)),
             Task("a", 5), Task("c", 3), Task("other", 99))
    assert solve(tasks, "end") == ("a", "z", "end"), "比较整条路径"
    assert solve(tasks[::-1], "end") == ("a", "z", "end")
    assert solve(tasks, "c") == ("c",)
    assert solve(tasks, "b") == ("c", "b")
    fork = (Task("r", 2), Task("x", 6, ("r",)), Task("y", 4, ("r",)),
            Task("q", 3, ("y",)), Task("t", 2, ("q", "x")))
    assert solve(fork, "t") == ("r", "y", "q", "t"), "不能只比较最后一段"
