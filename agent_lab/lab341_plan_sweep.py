"""LAB-341 每次调度前都有人调整队列，怎样让一轮检查有结束的时候？

一次巡检可以分多次调度。pending 为 None 表示按 current 的顺序开启新巡检。
传入 tuple 则只继续其中尚未检查的窗口，() 表示已结束，不自动开下一轮。
两份快照各自的 token 必须是非空字符串且唯一，区分大小写，其他字段可信。
limit 是本次最多检查的窗口数，整数 1 到 32，排除 bool。即使巡检已结束，
也要验证所有输入，非法抛 ValueError。

返回 (本次检查的 current 零基下标 tuple, 成功后剩余的窗口 tuple)。
按巡检开始时的顺序取满 limit 或直到耗尽。只保留 token、who、epoch、
version 都未变的窗口，关闭和换身份的窗口不占名额，新增窗口等下轮。
剩余部分也要清理失效项，使用 current 中最新的窗口记录，包括最新 seen。
本函数只制定计划，调用方查询成功后才采用剩余队列。假定关闭后重开的
窗口会更换 token 或授权代次，调度期间 current 固定。

提示：类比 Go worker pool，任务出队顺序与本次请求数组的下标各有用途。
目标为平均线性时间。复盘：为什么不能在每次 pending 为空时立刻填满本批？
如果查询会失败，巡检结束所需的调度次数还存在固定上界吗？
"""

from dataclasses import replace

from .answer_signals import READER, Subscription
from .subscription_queue import SubscriptionWindow

HOOK = "plan_sweep"
Queue = tuple[SubscriptionWindow, ...]


def solve(pending: Queue | None, current: Queue, limit: int) -> tuple[tuple[int, ...], Queue]:
    raise NotImplementedError("TODO LAB-341")


def check():
    base = Subscription(READER, 3, 7, 0)
    a, b, c, d, x = (SubscriptionWindow(name, base) for name in "ABCDX")
    old = (a, b, c, d)
    read = replace(d, sub=replace(base, seen=6))
    assert solve(None, (), 1) == ((), ())
    assert solve((), old, 32) == ((), ())
    assert solve(old, (), 1) == ((), ())
    assert solve(None, old, 2) == ((0, 1), (c, d))
    assert solve(old, (read, x, b, c), 2) == ((2, 3), (read,))
    assert solve((d,), (x, read, a), 32) == ((1,), ())
    assert solve((a,), (replace(a, token="a"),), 1) == ((), ())
    for changed in (replace(base, epoch=4), replace(base, version=8),
                    replace(base, who=replace(READER, tenant="南")),
                    replace(base, who=replace(READER, viewer="乙")),
                    replace(base, who=replace(READER, ticket="T8"))):
        current = (replace(b, sub=changed), read, c, x)
        assert solve(old, current, 1) == ((2,), (read,))
        assert solve((c, b, d), current, 1) == ((2,), (read,))
    many = tuple(replace(a, token=str(i)) for i in range(33))
    assert solve(None, many, 32) == (tuple(range(32)), many[32:])

    def invalid(pending, current, limit):
        try:
            solve(pending, current, limit)
        except ValueError:
            return
        raise AssertionError("检查本次容量及两份快照中的全部标识")

    for limit in (0, -1, True, 2.0, 33):
        invalid((), (), limit)
    for bad in (replace(b, token=""), replace(b, token=1), replace(b, sub=read.sub)):
        invalid((a, b, bad), old, 1)
        invalid((), (a, b, bad), 1)
        invalid(None, (a, b, bad), 1)
