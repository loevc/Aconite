"""LAB-122 · 成功返回的只读结果能否写入 Agent 上下文？

每次处理一次已发出的调用。工具在 start + job.cost 时完成，结果暂存到
write 才准备写入。时间线合法且截至 write（含）所属工单没有撤销才返回
True，否则返回 False。合法时间线要求开始时已到达且严格早于 deadline，
写入不早于完成。deadline 只约束开始。其他工单的撤销互不影响。
提示　类比 Go 生产者向 channel 投递结果，在消费者写入前再检查取消状态。
复盘　多线程下先读状态再写入，两个动作之间还可能发生什么？
"""

from .scheduler import Job
from .withdrawal import Delivery, Stop

HOOK = "publish_result"


def solve(item: Delivery, stops: tuple[Stop, ...]) -> bool:
    raise NotImplementedError("TODO LAB-122")


def check():
    job = Job("x", "X", "disk", 2, 4, 5)
    item = Delivery(job, 3, 10)
    assert solve(item, (Stop("Y", 1), Stop("X", 11))) is True
    assert solve(Delivery(job, 2, 7), ()) is True
    for at in (0, 3, 6, 8, 9, 10):
        assert solve(item, (Stop("X", 12), Stop("X", at))) is False, f"撤销时刻 {at}"
    for start, write in ((1, 10), (4, 10), (3, 7)):
        assert solve(Delivery(job, start, write), ()) is False, "拒绝非法时间线"
