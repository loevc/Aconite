"""LAB-121 · 工单撤销与排队过期同时发生。

pending 是尚未执行的登记表，包含未来才到达的作业和未清理的过期项。
每张工单第一次撤销后永久关闭，stops 可能乱序、重复或包含未来信号。
只返回截至 now 因撤销而终止的 key 元组，保持登记顺序。若作业先过期
则不计入撤销；撤销与 deadline 同时发生时撤销优先。无需等待 arrival。
提示　类比 Java 定时任务，取消注册可以发生在首次触发前。
复盘　为什么清理线程实际运行的时刻不能决定终止原因？
"""

from .scheduler import Job
from .withdrawal import Stop

HOOK = "prune_queue"


def solve(pending: tuple[Job, ...], stops: tuple[Stop, ...], now: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-121")


def check():
    jobs = (Job("z", "X", "logs", 6, 8, 1), Job("x", "X", "disk", 0, 2, 1),
            Job("y", "Y", "logs", 0, 9, 1), Job("a", "X", "status", 1, 3, 1))
    stops = (Stop("X", 7), Stop("X", 3), Stop("Y", 5), Stop("X", 3))
    assert solve(jobs, stops, 2) == ()
    assert solve(jobs, stops, 3) == ("z", "a"), "未来作业与同时过期的作业都受撤销影响"
    assert solve(jobs, stops[::-1], 10) == ("z", "y", "a")
    assert solve(jobs, (), 10) == ()
    assert solve((), stops, 9) == ()
    assert solve(jobs, (Stop("X", 0),), 0) == ("z", "x", "a")
