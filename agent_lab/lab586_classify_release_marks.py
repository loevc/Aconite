"""LAB-586 哪些检查点在所有最低费用方案中都要加固？

forward 是按步骤、批次时刻严格升序的 (步骤, 批次时刻, 正数量)
记录流。offers 是按步骤严格递增的 (检查点步骤, 加固费用) 流。
费用为非负整数，None 表示不能加固，仍正常尝试写入。最后一项
是已加固的终点，费用为 0，覆盖全部记录。检查点步骤为正，唯独
终点可为 0。两条流均只能遍历一次，无需完成 LAB-585。

步骤 0 直接归还，步骤 s>0 在首个 t>=s 的成功检查点归还。
只模拟一段按计划位置连续的失败，长度任意，不能包含加固点。
失败项不重试，其余写入成功。比全成功时每个名额多等一步计
一个名额步，任意单段故障的新增名额步都不得超过非负整数 budget。

只按加固总费用择优。返回 (必选, 可选, 未选)，三项都是升序
步骤元组，分别表示全部、部分、零个最优方案选中的点。终点
不参与分类，无法加固的点归入未选。无解返回 None。

N 条记录、M 次写入，目标时间 O(N+M log(M+1))，空间 O(M)。
步骤、数量和费用可达 10**15。避免枚举方案或依赖计数取余。

提示　类比 Java 工作流 DAG，把起点和终点也纳入路径。正反向
最低费用能帮助判断一个点能否入选。再想想一条最优路径若能
跨过某点，其相邻两次加固会覆盖哪个开区间？同一起点的多条
最优边，标记覆盖范围时需要逐条展开吗？
复盘　为什么两个不同的最优方案仍可能共享必选点？
"""

from collections.abc import Iterable

HOOK = "classify_release_marks"
Steps = tuple[int, ...]


def solve(
    forward: Iterable[tuple[int, int, int]], offers: Iterable[tuple[int, int | None]], budget: int,
) -> tuple[Steps, Steps, Steps] | None:
    raise NotImplementedError("TODO LAB-586")


def check():
    def run(rows, offers, budget, expected):
        assert solve(iter(rows), iter(offers), budget) == expected

    run((), ((0, 0),), 0, ((), (), ()))
    run(((0, 1, 9),), ((1, 0), (2, None), (3, 4), (4, 0)), 0, ((), (1,), (2, 3)))
    rows = ((1, 0, 1), (5, 0, 3))
    offers = ((1, 1), (3, 1), (5, 4), (6, 2), (9, 0))
    run(rows, offers, 2, ((5,), (1, 3), (6,)))
    run(rows, offers, 0, ((1, 5), (), (3, 6)))
    run(rows, ((1, 1), (3, 1), (5, None), (6, 2), (9, 0)), 2, None)
    rows = ((1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1))
    run(rows, ((2, 2), (5, 5), (6, 3), (10, 0)), 6, ((), (2, 5, 6), ()))
    run(rows, ((2, 2), (5, 9), (6, 3), (10, 0)), 6, ((2, 6), (), (5,)))
    run((), ((t, 0) for t in range(1, 72)), 0, ((), tuple(range(1, 71)), ()))
