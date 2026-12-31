"""LAB-584 各检查点加固费用不同，怎样花最少的钱守住等待预算？

forward 是按步骤、批次时刻严格升序的 (步骤, 批次时刻, 正数量)
记录流。offers 是按步骤严格递增的 (检查点步骤, 加固费用) 流。
费用为非负整数，None 表示无法加固，仍会按计划尝试写入。
最后一项是已加固的终点，费用为 0，覆盖所有记录。检查点步骤
为正，唯独终点可为 0。允许没有归还记录的检查点。

步骤 0 直接归还，步骤 s>0 在首个 t>=s 的成功检查点归还。
只模拟一段任意长度、按计划位置连续的失败，段内不能含加固点，
失败项不重试，其余写入成功。每个名额比全成功时多等一步就
新增一个名额步。任意单段故障新增的名额步不得超过非负整数
budget。只做离线规划，无需完成 LAB-583。

返回 (最低总费用, 新增加固步骤的升序元组)，排除终点。同价时
先选加固次数少的，再选步骤元组字典序最大的。无解返回 None。
两条流只能各遍历一次。N 条记录、M 次写入，目标时间 O(N+M)，
空间 O(M)。步骤、数量与单价可达 10**15。

提示　把相邻加固点之间的最坏等待看成一条边的可行条件。
从终点倒推时，可达的下一站范围会怎样移动？类比 Java 的
ArrayDeque，用单调队列维护候选，平局时留意候选的过期顺序。
复盘　为何不能先删掉无法加固的检查点，再计算正常归还时间？
"""

from collections.abc import Iterable

HOOK = "price_release_barriers"


def solve(
    forward: Iterable[tuple[int, int, int]], offers: Iterable[tuple[int, int | None]], budget: int,
) -> tuple[int, tuple[int, ...]] | None:
    raise NotImplementedError("TODO LAB-584")


def check():
    def run(rows, offers, budget, expected):
        assert solve(iter(rows), iter(offers), budget) == expected

    run((), ((0, 0),), 0, (0, ()))
    rows = ((0, 1, 9), (1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1), (8, 5, 8))
    offers = ((2, 2), (5, 9), (6, 3), (10, 0))
    run(rows, offers, 6, (5, (2, 6)))
    run(rows, offers, 40, (0, ()))
    run(rows, ((2, 2), (5, 5), (6, 3), (10, 0)), 6, (5, (5,)))
    run(rows, ((2, 0), (5, 0), (6, 0), (10, 0)), 12, (0, (6,)))
    run(rows, ((2, 2), (5, None), (6, 3), (10, 0)), 6, (5, (2, 6)))
    run(rows, ((2, 2), (5, None), (6, 3), (10, 0)), 3, None)
    run(((1, 0, 1),), ((1, None), (3, 4), (5, 4), (7, 0)), 4, (4, (5,)))
    n = 10**15
    run(((1, 0, n),), ((1, n), (n, 0)), n * (n - 1) - 1, (n, (1,)))
