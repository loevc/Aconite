"""LAB-530 两个节点都值得复查，哪一次独立取证能保证区分它们？

state 为 (仅漏记是否可能, 可跳过的非负下标闭区间或 None)。
rows 是 (前缀长度 k, 归档节点名, 计数) 元组，k 互异。若跳过
下标 i，i < k 时计数为 k-1，否则为 k。仅漏记始终读到 k。
原记录矛盾，suspects 是两个不同的候选节点名。分别排除任一候选
的全部记录后都有可行解释。无需完成 LAB-529。

offers 是一次性流，每项 (正前缀长度 k, 非负费用, 依赖节点集合)
表示可以补查的一条准确计数。集合包含直接和间接来源。仅接受与
原记录所有节点都无交集的来源。只有两个假设下所有可行解释预测
的读数集合互不相交，才保证一次区分。不能只比较两组代表样本。

返回 (k, 读到 k-1 时应复查的节点, 读到 k 时应复查的节点)。
优先费用最低，再选 k 最小，无合格查询返回 None。只规划，不调用
外部服务。位置可达 10**15，不枚举下标或为每个报价重扫原记录。

提示　类比 Java 的区间查询，先分别求两个假设下的极端位置。
复盘　只更换查询接口但仍读取相同的底层归档，算独立证据吗？
"""

from collections.abc import Iterable

HOOK = "choose_receipt_referee"
State = tuple[bool, tuple[int, int] | None]
Row = tuple[int, str, int]
Offer = tuple[int, int, frozenset[str]]


def solve(
    state: State, rows: tuple[Row, ...], suspects: tuple[str, str], offers: Iterable[Offer],
) -> tuple[int, str, str] | None:
    raise NotImplementedError("TODO LAB-530")


def check():
    state = (False, (0, 9))
    rows = ((2, "a", 1), (4, "b", 4), (7, "c", 6))
    pair = ("a", "b")
    src = frozenset({"d"})
    assert solve(state, rows, pair, iter(())) is None
    assert solve(state, rows, pair, iter(((1, 0, src), (5, 0, src), (7, 0, src)))) is None
    assert solve(state, rows, pair, iter(((2, 0, src | {"c"}), (4, 1, src | {"a"})))) is None
    offers = ((4, 3, src), (2, 5, src), (3, 3, src), (1, 0, src))
    assert solve(state, rows, pair, iter(offers)) == (3, "b", "a")
    assert solve(state, rows, pair[::-1], reversed(offers)) == (3, "b", "a")
    for k in (2, 4):
        assert solve(state, rows, pair, iter(((k, 0, src),))) == (k, "b", "a")
    n = 10**15
    tail = ((n, "b", n), (n + 1, "a", n))
    assert solve((True, (0, n - 1)), tail, pair, iter(((n, 1, src),))) == (n, "b", "a")
