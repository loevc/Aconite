"""LAB-588 一段时间内的加固报价同时撤回，如何在线回答追问？

forward 是按步骤、批次时刻严格升序的 (步骤, 批次时刻, 正数量)
记录流。offers 是按步骤严格递增的 (检查点步骤, 加固费用) 流。
费用为非负整数，None 表示无法加固。末项是已加固的终点，费用
为 0，覆盖全部记录。检查点步骤为正，唯独终点可为 0。

步骤 0 直接归还，步骤 s>0 在首个 t>=s 的成功检查点归还。任意
一段连续未加固写入可能失败，其余写入成功，失败项不重试。
与全成功相比，每个名额多等一步计一个名额步。任意单段故障
新增的名额步不得超过非负整数 budget。无需完成 LAB-587。

两条流各读一次。原计划无解返回 None，否则返回 (原最低费用,
查询函数)。调用查询函数 query(lo, hi) 时，独立撤回闭区间
[lo, hi] 内所有非终点报价，保留写入时刻，允许重选加固点。
返回相对原最低费用的增量，撤回后无解返回 None。0<=lo<=hi，
端点不必对应检查点。查询按任意顺序到达，不得互相影响。

N 条记录、M 次写入。预处理时间 O(N+M log(M+1))，空间
O(M log(M+1))，单次查询 O(log(M+1))。步骤、数量、价格和
查询端点可达 10**15。只在内存中构建索引。

提示　类比 Java 中共享未变节点的不可变快照。考虑跨过撤回区间
的相邻加固点，含虚拟起点和终点。按左侧候选逐个加入的顺序
保存线段树版本，为可达右端更新前缀费用，再结合右端后缀费用。
复盘　查询旧版本时下推标记，怎样避免污染其他版本？
"""

from collections.abc import Callable, Iterable

HOOK = "withdraw_quote_ranges"


def solve(
    forward: Iterable[tuple[int, int, int]], offers: Iterable[tuple[int, int | None]], budget: int,
) -> tuple[int, Callable[[int, int], int | None]] | None:
    raise NotImplementedError("TODO LAB-588")


def check():
    def run(rows, offers, budget, base, cases):
        cost, query = solve(iter(rows), iter(offers), budget)
        assert cost == base
        for lo, hi, expected in cases:
            assert query(lo, hi) == expected
        return query

    rows = ((1, 0, 1),)
    offers = ((1, 2), (3, 2), (5, 9), (7, 0))
    first = run(rows, offers, 4, 2, (
        (3, 5, 0), (1, 3, 7), (0, 7, None), (2, 2, 0), (1, 1, 0),
        (0, 4, 7), (5, 9, 0), (1, 3, 7)))
    run((), ((0, 0),), 0, 0, ((0, 0, 0),))
    run(rows, ((1, 0), (3, None), (5, 9), (7, 0)), 4, 0,
        ((1, 3, 9), (3, 5, 0), (0, 5, None)))
    assert solve(iter(rows), iter(((1, None), (7, 0))), 0) is None
    run(((1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1)),
        ((2, 2), (5, 9), (6, 3), (10, 0)), 6, 5,
        ((2, 4, 4), (5, 5, 0), (5, 6, None), (6, 10, 4)))
    n = 10**15
    run(((1, 0, n),), ((1, n), (n, 0)), 0, n, ((2, n, 0), (0, 1, None)))
    assert first(1, 3) == 7
