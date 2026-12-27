"""LAB-183 用发报告时的证据决定是否补查。

首先调用一次 judge(initial)，它按预定报告时间计算年龄。observed 直接返回。
否则调用一次 schedule()，按顺序逐个 fetch(slot)。None 表示超时，继续下一项。
首次收到 Sample 就停止调用，把它追加到原始记录末尾，返回这次 judge 的结果，
即使仍要求补查也停止。空计划或全部超时则原样返回初判。回调异常直接传播。
模拟器负责等待和扣费。不要提前发出备用请求，也不要自行构造 Decision。

提示：类比 Go 顺序调用备用服务。把“拿到响应”和“可以据此回答”分开考虑。
复盘：为什么不应该在第一个工具超时后把整笔预算重新交给规划器？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .freshness import Decision, LIVE, OLD, Sample
from .timed_refresh import Slot

HOOK = "timed_report"


def solve(initial: tuple[Sample, ...], judge: Callable[[tuple[Sample, ...]], Decision],
          schedule: Callable[[], tuple[Slot, ...]], fetch: Callable[[Slot], Sample | None]) -> Decision:
    raise NotImplementedError("TODO LAB-183")


def check():
    slots = (Slot("a", 1), Slot("b", 5), Slot("c", 10))
    ready = Decision("observed", "40%", (7, 10))
    old = Decision("expired")
    unused = Mock(side_effect=AssertionError)
    assert solve((LIVE,), Mock(return_value=ready), unused, unused) is ready
    for plan in ((), slots):
        judge = Mock(return_value=old)
        fetch = Mock(return_value=None)
        assert solve((OLD,), judge, lambda: plan, fetch) is old
        assert fetch.call_args_list == [call(s) for s in plan]
        judge.assert_called_once_with((OLD,))
    for final in (ready, Decision("conflict")):
        flow = Mock()
        flow.judge.side_effect = [old, final]
        flow.schedule.return_value = slots
        flow.fetch.side_effect = [None, LIVE]
        assert solve((OLD,), flow.judge, flow.schedule, flow.fetch) is final
        assert flow.mock_calls == [call.judge((OLD,)), call.schedule(), call.fetch(slots[0]),
                                   call.fetch(slots[1]), call.judge((OLD, LIVE))]
