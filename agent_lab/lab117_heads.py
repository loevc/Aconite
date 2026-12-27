"""LAB-117 · 每张工单保留一个可以开始的队首作业。

jobs 中 key 唯一，顺序可能打乱。arrival 是到达时刻，deadline 是开始执行的
排他截止时刻。只考虑 arrival <= now < deadline 的作业。每张工单按到达时间
先后取第一个，同一时刻按原输入位置决胜。将选出的作业也按上述顺序排列，
返回 key 元组。过期项不挡住后续作业。cost 是运行耗时，不用来判断是否过期。
提示　类比 Go 中维护多条生产者队列。先想清楚还没到达的任务该不该占队首。
复盘　如果 deadline 要求的是完成时间，调度前还需要哪项估计？
"""

from .scheduler import Job

HOOK = "heads"


def solve(jobs: tuple[Job, ...], now: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-117")


def check():
    jobs = (Job("z", "A", "logs", 3, 9, 5), Job("a", "B", "disk", 3, 7, 1),
            Job("b", "A", "disk", 1, 4, 8), Job("c", "C", "logs", 2, 8, 2),
            Job("d", "B", "logs", 3, 10, 1))
    assert solve(jobs, 0) == ()
    assert solve(jobs, 3) == ("b", "c", "a"), "同工单按到达时间选择"
    assert solve(jobs, 4) == ("c", "z", "a"), "边界过期与稳定顺序"
    assert solve(jobs, 7) == ("c", "z", "d")
    assert solve(jobs, 10) == ()
    assert solve((), 2) == ()
