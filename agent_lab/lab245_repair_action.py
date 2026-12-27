"""LAB-245 模型还值得再试一次吗？

previous 是上一次合并前的问题元组，初次为 None。current 是最新复核结果。
remaining 是剩余模型修订次数，非负整数。按以下优先级返回动作：
无问题立即 publish。只剩 foreign 则 strip，运行时本地清除，不占模型次数。
其余情况下，若已经合并过一次，当前有问题的可信编号集合必须是上次的真子集，
否则 fallback。仅改变错误码或丢掉陌生项不算进展。忽略 foreign 的空编号。
仍有进展或首次检查时，有余额就 retry，没余额则 fallback。输入只读。

提示：类比 Go 的重试循环，既要检查剩余次数，也要判断下一轮是否更接近目标。
复盘：r2 修好了却破坏了 r1，为什么只看错误数量不够？
"""

from .citation_repair import Issue

HOOK = "repair_action"


def solve(previous: tuple[Issue, ...] | None, current: tuple[Issue, ...], remaining: int) -> str:
    raise NotImplementedError("TODO LAB-245")


def check():
    one = (Issue("r1", "missing"),)
    two = (Issue("r2", "state"), *one)
    foreign = (Issue(None, "foreign"),)
    assert solve(None, (), 0) == "publish"
    assert solve(two, (), 0) == "publish"
    assert solve(None, foreign, 0) == "strip"
    assert solve(two, one, 1) == "retry"
    assert solve(None, two, 1) == "retry"
    assert solve(None, two, 0) == "fallback"
    assert solve(two, one, 0) == "fallback"
    assert solve(one + foreign, (Issue("r1", "content"),), 3) == "fallback"
    assert solve(two, (Issue("r3", "missing"),), 2) == "fallback"
    assert solve(one, two, 2) == "fallback"
