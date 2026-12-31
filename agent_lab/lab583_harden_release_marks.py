"""LAB-583 哪些检查点必须加固，才能把一次连续故障的损失控制在预算内？

forward 是按步骤、批次时刻严格升序的 (步骤, 批次时刻, 正数量)
记录流。marks 为按 t 严格递增的检查点流 (t, t)，最后一项是
已加固的终点，覆盖所有记录。检查点步骤为正，唯独终点可为 0。
允许空批次。步骤 0 直接归还，步骤 s>0 在首个 t>=s 的成功
检查点归还。两个输入均为一次性流，无需完成 LAB-582。

加固保证该次写入成功。只模拟一段任意长度、按计划位置连续的
写入失败，段内不能含加固点，其余写入全部成功。失败项不重试。
每个名额比全成功时多等一步就新增一个名额步。要求任意这样的
单段故障新增的名额步总数都不超过非负整数 budget。只离线规划。

返回新增加固步骤的升序元组，排除终点。先最小化加固次数，
再选字典序最大的元组，尽量推迟首次加固。无需加固返回 ()。
N 条记录、M 次写入，目标时间 O(N+M)，除输出外额外空间 O(1)。
步骤和数量可达 10**15，禁止逐步展开。

提示　类比 Go 消费者设置同步提交屏障。上一个屏障之后，假设
所有写入都失败，下一次成功时会积累多少额外等待？考虑如何
用两个累计量试探再跳过一次写入的代价。
复盘　首次超预算的失败区间里，为什么至少要选一个加固点？
"""

from collections.abc import Iterable

HOOK = "harden_release_marks"


def solve(
    forward: Iterable[tuple[int, int, int]], marks: Iterable[tuple[int, int]], budget: int,
) -> tuple[int, ...]:
    raise NotImplementedError("TODO LAB-583")


def check():
    def run(rows, times, budget, expected):
        assert solve(iter(rows), ((t, t) for t in times), budget) == expected

    run((), (0,), 0, ())
    run(((0, 1, 9), (9, 2, 4)), (1, 3, 9), 0, ())
    rows = ((0, 1, 9), (1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1), (8, 5, 8))
    times = (2, 5, 6, 10)
    run(rows, times, 0, (2, 5, 6))
    run(rows, times, 5, (2, 6))
    run(rows, times, 6, (5,))
    run(rows, times, 12, (6,))
    run(rows, times, 40, ())
    run(((1, 0, 1),), (1, 3, 5, 7), 4, (5,))
    n = 10**15
    run(((1, 0, n),), (1, n), n * (n - 1) - 1, (1,))
