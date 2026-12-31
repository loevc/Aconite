"""LAB-582 给定额外等待预算，能保证承受几次连续写入失败？

forward 是按步骤、批次时刻严格升序的 (步骤, 批次时刻, 正数量)
记录流。marks 是按 t 严格递增的检查点流 (t, t)，共 M 项。
终点必定成功，覆盖全部记录。检查点步骤为正，唯独终点可为 0。
两条流都只能遍历一次，允许没有名额可归还的检查点。

步骤 0 直接归还。步骤 s>0 在首个 t>=s 的成功检查点归还。
模拟一段按计划位置连续的失败，跳过这些写入，其余写入成功。
与全成功相比，每个名额多等一步计一个名额步。budget 为非负
整数，恰好用完也安全。无需完成 LAB-581，只在内存中推演。

返回 (k, 反例)。k 是 0 到 M-1 中最大的整数，使得从任意位置
开始、长度不超过 k 的合法故障都安全。若 k=M-1，反例为 None。
否则在长度 k+1 的超预算故障中选起点最早的一段，反例格式为
(新增名额步, 首次失败步骤, 恢复成功步骤)。后面可能有更贵的故障。

N 条归还记录，目标时间 O(N+M)，额外空间 O(M)。步骤和数量
可达 10**15。提示　类比 Java ArrayDeque 维护可变长度窗口。
固定恢复点时，去掉最早的失败项，新增等待会变大吗？考虑如何
在收缩窗口时保存证据。复盘　为何找到最长安全窗口还不足以承诺 k？
"""

from collections.abc import Iterable

HOOK = "release_tolerance"


def solve(
    forward: Iterable[tuple[int, int, int]], marks: Iterable[tuple[int, int]], budget: int,
) -> tuple[int, tuple[int, int, int] | None]:
    raise NotImplementedError("TODO LAB-582")


def check():
    def run(rows, times, budget, expected):
        assert solve(iter(rows), ((t, t) for t in times), budget) == expected

    run((), (0,), 0, (0, None))
    run(((0, 2, 7), (9, 1, 3)), (2, 6, 9), 0, (2, None))
    rows = ((0, 1, 9), (1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1), (8, 5, 8))
    times = (2, 5, 6, 10)
    run(rows, times, 5, (0, (6, 2, 5)))
    run(rows, times, 6, (1, (12, 2, 6)))
    run(rows, times, 12, (1, (24, 5, 10)))
    run(rows, times, 24, (2, (40, 2, 10)))
    run(rows, times, 40, (3, None))
    run(((1, 2, 2), (4, 0, 5)), (1, 2, 3, 4, 9), 3, (0, (25, 4, 9)))
    n = 10**15
    run(((1, 0, n),), (1, n), n * (n - 1) - 1, (0, (n * (n - 1), 1, n)))
