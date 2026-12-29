"""LAB-342 首次查询超时后，怎样保留这一轮的检查范围？

实现一次调度。将 pending、current、limit 原样交给 LAB-341 的 plan 一次，
由它校验并返回可信的 (选中下标, 成功后剩余名单)。计划异常原样传播。
按选中顺序把 current 中的 sub 组成 tuple，非空才调用一次 LAB-338 风格的
poll。调用方已绑定只读快照，本题无需写 SQL。两次调度之间窗口可能重排。

返回 subscription_queue.SweepResult。查询成功（包括没有变化）或无项可查时，
采用计划剩余名单，retry=False。将事件由批内下标转换成窗口 token，顺序与
状态不变。poll 的结果可信，事件仅用于本次快照内调度，不更新 seen。

仅当 poll 抛出 TimeoutError 时，返回空事件、retry=True，保留传入的 pending
原值。首次 pending 为 None 时冻结开轮的 current 全部窗口作为待查名单。
不要在本次调用里循环重试、等待或重新规划。其他异常原样传播。

提示：类比 Java 消费者提交 offset，区分批次安排和确认完成两个时刻。
复盘：若查询已经成功，但下游发送通知失败，这个返回值能保证通知送达吗？
"""

from collections.abc import Callable
from unittest.mock import Mock

from .answer_signals import READER, Subscription
from .subscription_queue import SubscriptionWindow, SweepResult

HOOK = "sweep_step"
Queue = tuple[SubscriptionWindow, ...]
Plan = Callable[[Queue | None, Queue, int], tuple[tuple[int, ...], Queue]]
Poll = Callable[[tuple[Subscription, ...]], tuple[tuple[int, str], ...]]


def solve(pending: Queue | None, current: Queue, limit: int, plan: Plan, poll: Poll) -> SweepResult:
    raise NotImplementedError("TODO LAB-342")


def check():
    a, b, c, x = (SubscriptionWindow(t, Subscription(READER, 3, 7, i))
                  for i, t in enumerate("ABCX"))
    old, now = (a, b, c), (x, c, b, a)
    plan = Mock(return_value=((3, 2), (c,)))
    poll = Mock(return_value=((0, "reset"), (1, "stale")))
    assert solve(old, now, 2, plan, poll) == SweepResult((c,), (("A", "reset"), ("B", "stale")), False)
    plan.assert_called_once_with(old, now, 2)
    poll.assert_called_once_with((a.sub, b.sub))
    assert solve(old, now, 2, plan, Mock(return_value=())) == SweepResult((c,), (), False)
    twin = SubscriptionWindow("T", a.sub)
    both = (a, twin)
    assert solve(None, both, 2, Mock(return_value=((0, 1), ())),
                 Mock(return_value=((1, "changed"),))) == SweepResult((), (("T", "changed"),), False)
    for pending, current, indices in ((None, old, (0, 1)), (old, now, (3, 2))):
        plan = Mock(return_value=(indices, (c,)))
        poll = Mock(side_effect=TimeoutError())
        assert solve(pending, current, 2, plan, poll) == SweepResult(old, (), True)
        plan.assert_called_once_with(pending, current, 2)
        poll.assert_called_once_with((a.sub, b.sub))
    poll = Mock()
    assert solve((), now, 1, Mock(return_value=((), ())), poll) == SweepResult((), (), False)
    poll.assert_not_called()
    for planner_error, error in ((True, TimeoutError()), (True, ValueError()), (False, OSError())):
        plan = Mock(side_effect=error) if planner_error else Mock(return_value=((0, 1), (c,)))
        poll = Mock(side_effect=error)
        try:
            solve(None, old, 2, plan, poll)
        except Exception as exc:
            assert exc is error and poll.call_count == int(not planner_error)
        else:
            raise AssertionError("仅处理查询阶段的超时")
