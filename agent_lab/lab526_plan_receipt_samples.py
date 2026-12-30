"""LAB-526 只能并行补查一批历史计数，最少要读几个位置？

state 是 (仅漏记是否可能, 可跳过的步骤下标闭区间或 None)。
区间内每个下标算一种解释，仅漏记另算一种。无需完成 LAB-525。
sites 是严格递增的可查前缀长度元组。若跳过下标 i，前 k 步的
执行计数在 i < k 时为 k-1，否则为 k。仅漏记时计数始终为 k。

一次选定所有查询，不能根据返回值追加。对任意可能的一组返回值，
要求与其相符的解释数不超过正整数 cap。返回查询数量最少的升序
元组，并列时选字典序最大的。无需查询返回 ()，无法满足返回 None。
初始没有任何解释时也返回 None，避免把矛盾当作已查清。

位置均为非负整数，可达 10**15。只扫描可查位置，不展开候选区间。
提示　类比 Go 中对有序数据分片，把仅漏记放在所有跳步候选之后。
复盘　同一批里的后续查询为何不能拆开已经落在首个切点左侧的候选？
"""

HOOK = "plan_receipt_samples"
State = tuple[bool, tuple[int, int] | None]


def solve(state: State, sites: tuple[int, ...], cap: int) -> tuple[int, ...] | None:
    raise NotImplementedError("TODO LAB-526")


def check():
    assert solve((False, None), (), 1) is None
    assert solve((True, None), (0, 1), 1) == ()
    assert solve((False, (2, 3)), (), 2) == ()
    assert solve((True, (2, 3)), (), 2) is None
    assert solve((True, (2, 3)), (0, 2, 3, 4, 8), 2) == (8,)
    assert solve((True, (2, 3)), (3, 4, 8), 1) == (3, 8)
    assert solve((False, (0, 9)), (1, 3, 5, 7, 9), 4) == (3, 7)
    assert solve((False, (0, 9)), (1, 3, 8, 9), 4) is None
    assert solve((False, (0, 9)), tuple(range(11)), 4) == (4, 8)
    assert solve((True, (2, 6)), (2, 3, 4, 5, 6, 7), 2) == (4, 6)
    n = 10**15
    assert solve((False, (0, n - 1)), (1, n // 2, n), n // 2) == (n // 2,)
