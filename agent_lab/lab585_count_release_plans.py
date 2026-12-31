"""LAB-585 最低费用的检查点加固方案唯一吗？

forward 是按步骤、批次时刻严格升序的 (步骤, 批次时刻, 正数量)
记录流。offers 是按步骤严格递增的 (检查点步骤, 加固费用) 流。
费用为非负整数，None 表示该点无法加固，仍正常尝试写入。
终点是最后一项，已加固且费用为 0，覆盖所有记录。检查点步骤
为正，唯独终点可为 0。无需完成 LAB-584。

步骤 0 直接归还，步骤 s>0 在首个 t>=s 的成功检查点归还。
模拟一段任意长度、按计划位置连续的失败，段内不能有加固点，
失败项不重试，其余写入成功。相对全成功时，每个名额多等一步
计一个名额步。任何单段故障新增的名额步都不能超过非负预算 budget。

只按总费用择优。不同的新增加固步骤集合各算一种，包含免费点
与否也算区别，终点固定。返回 (最低费用, 最优方案数对 modulus
取余, 最优方案是否唯一)，无解返回 None。modulus 为至少 2 的
整数。两条流均只能遍历一次。步骤、数量和费用可达 10**15。
N 条记录、M 次写入，目标时间 O(N+M log(M+1))，空间 O(M)。

提示　按最后一个加固点划分方案。想想怎样用线段树聚合可行
前驱的最低费用和并列方案数。类比 Go 分片统计，每个分片除了
余数还要保留什么，合并后才能判断唯一性？
复盘　若某个前驱有两种最优方案，模 2 的结果能否代表可达性？
"""

from collections.abc import Iterable

HOOK = "count_release_plans"


def solve(
    forward: Iterable[tuple[int, int, int]], offers: Iterable[tuple[int, int | None]],
    budget: int, modulus: int,
) -> tuple[int, int, bool] | None:
    raise NotImplementedError("TODO LAB-585")


def check():
    def run(rows, offers, budget, modulus, expected):
        result = solve(iter(rows), iter(offers), budget, modulus)
        assert result == expected
        if expected is not None:
            assert result[2] is expected[2]

    run((), ((0, 0),), 0, 2, (0, 1, True))
    rows = ((0, 1, 9), (1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1), (8, 5, 8))
    run(rows, ((2, 2), (5, 9), (6, 3), (10, 0)), 6, 7, (5, 1, True))
    run(rows, ((2, 2), (5, 5), (6, 3), (10, 0)), 6, 2, (5, 0, False))
    run(rows, ((2, 0), (5, 0), (6, 0), (10, 0)), 6, 4, (0, 1, False))
    run(rows, ((2, 2), (5, None), (6, 3), (10, 0)), 3, 7, None)
    run(((1, 0, 1), (5, 0, 3)), ((1, 1), (3, 1), (5, 4), (8, 0)), 2, 2,
        (5, 0, False))
    run((), ((t, 0) for t in range(1, 72)), 0, 97, (0, pow(2, 70, 97), False))
