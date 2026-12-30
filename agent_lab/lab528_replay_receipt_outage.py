"""LAB-528 Agent 声称某次归档故障留下七种解释，审查人能复现吗？

state 为 (仅漏记是否可能, 可跳过的非负下标闭区间或 None)。仅漏记
算一种解释，每个下标另算一种。queries 为按前缀长度 k 严格递增的
(k, 节点名) 元组。跳过下标 i 时，若 i < k，计数为 k-1，否则为 k。
仅漏记时计数始终为 k。无需完成 LAB-527。

检查一份具体记录。offline 是离线节点集合，必须全在查询计划内，
数量不超过非负预算 budget。readings 是乱序的 (k, 计数) 一次性流，
必须恰好覆盖每个在线查询一次。拒绝重复、计划外、离线节点的读数，
也拒绝无任何解释支持的读数组合。位置和计数均为非负整数。

仅当记录有效且与全部读数相符的解释数恰好等于正整数 claimed 时
返回 True，其他情况返回 False。位置可达 10**15，不展开候选区间。
提示　类比 Go 里按请求编号核销批量响应。条数相等能证明完整吗？
复盘　复现七种解释为何仍不足以证明不存在留下八种解释的故障？
"""

from collections.abc import Iterable

HOOK = "replay_receipt_outage"
State = tuple[bool, tuple[int, int] | None]


def solve(
    state: State, queries: tuple[tuple[int, str], ...], budget: int,
    offline: frozenset[str], readings: Iterable[tuple[int, int]], claimed: int,
) -> bool:
    raise NotImplementedError("TODO LAB-528")


def check():
    state = (False, (0, 9))
    queries = ((2, "a"), (4, "b"), (7, "b"), (9, "a"))
    lost = frozenset({"b"})
    valid = ((9, 8), (2, 2))
    assert solve(state, queries, 1, lost, iter(valid), 7) is True
    assert solve(state, queries, 1, lost, iter(((2, 1), (9, 8))), 2) is True
    assert solve(state, queries, 1, lost, iter(valid), 6) is False
    assert solve(state, queries, 0, lost, iter(valid), 7) is False
    assert solve(state, queries, 2, lost | {"x"}, iter(valid), 7) is False
    assert solve(state, queries, 1, lost, iter(((2, 2),)), 8) is False
    assert solve(state, queries, 1, lost, iter(((2, 2), (2, 2))), 8) is False
    assert solve(state, queries, 1, lost, iter(valid + ((4, 4),)), 5) is False
    for bad in (valid[:1], valid * 2, ((2, 2), (2, 2)), valid + ((4, 4),),
                valid + ((10, 9),), ((2, 1), (9, 9)), ((2, 0), (9, 8))):
        assert solve(state, queries, 1, lost, iter(bad), 7) is False, bad
    assert solve(state, queries, 2, frozenset({"a", "b"}), iter(()), 10) is True
    assert solve((True, (2, 3)), ((3, "a"),), 0, frozenset(), iter(((3, 3),)), 2) is True
    assert solve((True, None), (), 0, frozenset(), iter(()), 1) is True
    assert solve((False, None), (), 0, frozenset(), iter(()), 1) is False
    assert solve((True, (1, 10**15)), (), 0, frozenset(), iter(()), 10**15 + 1) is True
