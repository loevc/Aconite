"""LAB-421 并行会话崩溃后，哪些上下文可以一起恢复？

durable 映射流名到已连续落盘的条数。每条流只可恢复从 1 开始的前缀，
长度可为 0。Dependency(stream, position, source, required) 表示要保留
stream 的第 position 条，就必须保留 source 的前 required 条。
两个位置均为正整数。所有流都已登记，依赖来自可信的无环事件历史，
但边可能乱序、重复，也可能涉及尚未落盘的事件。

返回包含全部流名的新字典。每条流都不能超过落盘位置，所有保留事件的
依赖都必须满足。在此前提下，每条流都要尽可能长。不得修改输入。
位置可能达到 10**15，禁止按事件编号逐条扫描。设有 n 条流、m 条边，
目标时间 O(n + m log(m+1))，空间 O(n + m)。

提示　类比 Go 服务从多个日志分区恢复消费进度。某条流的可读位置下降时，
哪些边刚刚失去上游支持？考虑按来源分组，并记录哪些边已处理过。
复盘　为什么恢复时暂时不可见的后缀仍值得保留在磁盘上？
"""

from .context_checkpoint import Dependency

HOOK = "consistent_prefixes"


def solve(durable: dict[str, int], edges: tuple[Dependency, ...]) -> dict[str, int]:
    raise NotImplementedError("TODO LAB-421")


def check():
    assert solve({}, ()) == {}
    n = 10**15
    durable = {"tool": 2, "note": n, "answer": 7, "idle": 0}
    first = Dependency("note", 5, "tool", 3)
    second = Dependency("answer", 3, "note", 5)
    edges = (second, Dependency("answer", 2, "note", 4), first, first,
             Dependency("note", 5, "tool", 2), Dependency("answer", 9, "idle", 1))
    expected = {"tool": 2, "note": 4, "answer": 2, "idle": 0}
    for order in (edges, edges[::-1]):
        assert solve(durable, order) == expected
    assert durable == {"tool": 2, "note": n, "answer": 7, "idle": 0}
    full = {**durable, "tool": 3}
    restored = solve(full, edges)
    assert restored == full and restored is not full
    assert solve(durable, (Dependency("note", 1, "idle", 1), second)) == {
        **durable, "note": 0, "answer": 2}
    # 一条流可能先后收到两次回退，第二次还会影响下游。
    chain = (Dependency("answer", 6, "tool", 3), Dependency("note", 8, "answer", 6),
             Dependency("note", 12, "idle", 1))
    assert solve(durable, chain) == {**durable, "answer": 5, "note": 7}
