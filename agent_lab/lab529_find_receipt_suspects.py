"""LAB-529 归档读数互相矛盾，单独排除哪个节点后能恢复一致？

state 为 (仅漏记是否可能, 可跳过的非负下标闭区间或 None)。
每个下标算一种解释，仅漏记另算一种。rows 是乱序的一次性记录流，
每项为 (前缀长度 k, 节点名, 计数)。k 互异，长度和计数为非负整数。
跳过下标 i 时，若 i < k 则计数为 k-1，否则为 k。仅漏记时恒为 k。
节点可能报告不符合模型的数值。无需完成 LAB-528。

若全部记录已有共同解释，返回 None。不一致时，分别假设某一个
节点的全部记录都不可信。返回所有能使剩余记录恢复一致的
(节点名, 剩余解释数) 元组，按节点名升序排列。没有候选时返回 ()。
只做假设检验，不改写记录。候选节点并不等于已确认的故障节点。

位置可达 10**15。n 条记录、m 个节点，目标时间 O(n + m log m)，
额外空间 O(m)。提示　类比 Java Stream 按节点分组归约，思考如何
用前后两段的约束跳过一组。复盘　只去掉最先冲突的一条有什么风险？
"""

from collections.abc import Iterable

HOOK = "find_receipt_suspects"
State = tuple[bool, tuple[int, int] | None]
Row = tuple[int, str, int]


def solve(state: State, rows: Iterable[Row]) -> tuple[tuple[str, int], ...] | None:
    raise NotImplementedError("TODO LAB-529")


def check():
    state = (False, (0, 9))
    rows = ((2, "a", 1), (4, "b", 4), (7, "c", 6))
    assert solve(state, iter(())) is None
    assert solve(state, iter(rows[1:])) is None
    assert solve(state, reversed(rows)) == (("a", 3), ("b", 2))
    assert solve(state, iter(rows + ((9, "a", 9),))) == (("a", 3),)
    assert solve(state, iter(rows + ((9, "d", 9),))) == ()
    assert solve((False, None), iter(rows)) == ()
    assert solve((True, None), iter(((2, "b", 1),))) == (("b", 1),)
    assert solve((True, (0, 9)), iter(((2, "x", 0), (3, "x", 4)))) == (("x", 11),)
    assert solve((True, (2, 3)), iter(((4, "a", 4), (5, "b", 4)))) == (("a", 2), ("b", 1))
    assert solve(state, iter(((2, "x", 0), (3, "y", 4)))) == ()
    many = ((k, str(k), k if k else 1) for k in range(20001))
    assert solve((False, (0, 10**15)), many) == (("0", 10**15 - 19999),)
