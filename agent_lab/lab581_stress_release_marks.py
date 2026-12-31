"""LAB-581 连续几次检查点写入失败，哪一段最拖累名额归还？

forward 是正向归还流，每条为 (步骤, 批次时刻, 正数量)，按步骤、
时刻严格升序。marks 是按 t 严格递增的检查点流，每项为 (t, t)。
最后一项为必定成功的终点，覆盖所有记录。除终点可以为 0 外，
检查点步骤均为正。无需完成 LAB-580，允许检查点没有名额可归还。

步骤 0 直接归还，步骤 s>0 等到首个 t>=s 的成功检查点才归还。
模拟恰好 width 次连续写入失败，按计划中的位置连续，跳过失败
项且不重试，其余写入均成功。width 为正整数。只做离线推演。

返回 (相对全成功时新增的名额步, 首次失败步骤, 恢复成功步骤)，
使新增名额步最大，平局取最早失败。每个名额多等一步计一个
名额步。若终点前不足 width 次写入，返回 None。合法窗口即使
没有造成延迟，也要报告。步骤与数量可达 10**15。

两条输入流均只能遍历一次。N 条记录，M 次写入，目标时间
O(N+M)，额外空间 O(min(width, M))。不要按步骤号展开。

提示　类比 Go 消费者按提交点批量确认消息。先想每次正常提交
会归还多少名额，再想窗口移动后，哪些统计量可以复用。
复盘　两个相邻写入同时失败时，为何不能直接相加各自的单次损失？
"""

from collections.abc import Iterable

HOOK = "stress_release_marks"


def solve(
    forward: Iterable[tuple[int, int, int]], marks: Iterable[tuple[int, int]], width: int,
) -> tuple[int, int, int] | None:
    raise NotImplementedError("TODO LAB-581")


def check():
    def run(rows, times, width, expected):
        assert solve(iter(rows), ((t, t) for t in times), width) == expected

    run((), (0,), 1, None)
    run((), (1, 4, 8), 3, None)
    run(((0, 2, 8), (8, 4, 3)), (1, 4, 8), 1, (0, 1, 4))
    run(((1, 0, 2), (3, 0, 1)), (1, 3, 7), 1, (4, 1, 3))
    rows = ((0, 1, 9), (1, 2, 2), (4, 1, 1), (5, 3, 3), (6, 1, 1), (8, 5, 8))
    run(rows, (2, 5, 6, 10), 1, (6, 2, 5))
    run(rows, (2, 5, 6, 10), 2, (24, 5, 10))
    run(rows, (2, 5, 6, 10), 3, (40, 2, 10))
    run(((2, 1, 4),), (1, 3, 5, 6), 2, (12, 3, 6))
    n = 10**15
    run(((1, 0, n),), (1, n), 1, (n * (n - 1), 1, n))
