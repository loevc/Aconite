"""LAB-118 · 分配下一次执行机会。

ready 已按优先顺序排列，每张工单最多一个队首。选择历史服务毫秒 used
除以该工单权重 weights 后最小的作业，返回 key。平局保留先出现者。
缺省服务量为 0，缺省权重为 1。只检查候选工单，遇到负服务量或非正权重
抛 ValueError。空队列返回 None。不改输入，不计本次 cost。
提示　想想 Java 里用 double 比较两个很大的 long 会丢掉什么信息。
复盘　为什么按调用次数平均分配会偏向耗时长的工具？
"""

from .scheduler import Job

HOOK = "fair"


def solve(ready: tuple[Job, ...], used: dict[str, int], weights: dict[str, int]) -> str | None:
    raise NotImplementedError("TODO LAB-118")


def check():
    ready = (Job("z", "A", "logs", 0, 9, 8), Job("b", "B", "disk", 0, 9, 1))
    used, weights = {"A": 6, "B": 3}, {"A": 2}
    assert solve((), {}, {}) is None
    assert solve(ready, used, {}) == "b"
    assert solve(ready, used, weights) == "z"
    assert solve(ready[::-1], used, weights) == "b"
    assert solve(ready, used, {"A": 3}) == "z"
    assert used == {"A": 6, "B": 3} and weights == {"A": 2}
    assert solve(ready, {"A": 1}, {"C": 0}) == "b"
    assert solve(ready, {"A": 10**18 + 1, "B": 10**18}, {}) == "b"
    for history, shares in (({"B": -1}, {}), ({}, {"B": 0}), ({}, {"A": -1})):
        try:
            solve(ready, history, shares)
        except ValueError:
            continue
        raise AssertionError("检查所有候选工单的服务量和权重")
