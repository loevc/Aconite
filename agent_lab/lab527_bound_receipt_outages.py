"""LAB-527 并行补查依赖多个归档节点，一个节点离线会留下多少种解释？

state 为 (仅漏记是否可能, 可跳过的下标闭区间或 None)。每个下标
是一种解释，仅漏记另算一种。queries 按前缀长度 k 严格递增，元素
为 (k, 归档节点名)。若跳过下标 i，查询 k 在 i < k 时读到 k-1，
否则读到 k。仅漏记始终读到 k。无需完成 LAB-526。

最多有 budget 个不同节点离线。同一节点的全部查询同时丢失，其余
读数准确。返回所有离线组合及可能读数下，仍无法区分的最大解释数。
初始没有解释返回 0。预算和位置均为非负整数，位置可达 10**15。

要求按查询条数线性处理，不枚举节点组合或候选下标。
提示　两种解释之间，哪些查询能区分它们？类比 Java 中用频次表
维护滑动窗口内不同来源的个数。复盘　若多个前缀都大于最大候选
下标，它们由不同节点保管时，能否只保留其中一个？
"""

HOOK = "bound_receipt_outages"
State = tuple[bool, tuple[int, int] | None]


def solve(state: State, queries: tuple[tuple[int, str], ...], budget: int) -> int:
    raise NotImplementedError("TODO LAB-527")


def check():
    assert solve((False, None), (), 1) == 0
    assert solve((True, None), ((1, "a"),), 1) == 1
    assert solve((True, (2, 6)), (), 0) == 6
    state = (False, (0, 9))
    cuts = ((2, "a"), (4, "b"), (7, "b"), (9, "a"))
    assert solve(state, cuts, 0) == 3
    assert solve(state, cuts, 1) == 7
    assert solve(state, cuts, 2) == 10
    assert solve(state, ((2, "a"), (4, "b"), (7, "a"), (9, "b")), 1) == 5
    tail = ((1, "a"), (4, "b"), (7, "c"), (8, "d"))
    assert solve((True, (2, 3)), tail, 1) == 2
    assert solve((True, (2, 3)), tail, 3) == 3
    assert solve((False, (0, 10**15)), ((1, "a"),), 0) == 10**15
    many = tuple((i, str(i % 100)) for i in range(1, 20001))
    assert solve((False, (0, 20000)), many, 50) == 51
