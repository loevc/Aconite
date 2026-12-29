"""LAB-336 查询刚返回 pending，生成者就完成了。如何避免错过通知？

budget 是本轮最多查询次数，必须为非负整数，排除 bool，否则先抛 ValueError。
三个回调均已绑定同一读者的请求范围。每轮先调用一次 revision() 记下变化序号，
然后 probe() 一次，返回 LAB-335 的 (状态, 回答或 None)。回调负责重新核对权限。

answered、review、unavailable 直接返回原结果。只有 pending 允许等待，未知状态
抛 ValueError。还有查询次数时，调用一次 wait_after(本轮查询前序号)，它在
已发生变化时立即返回 True，也可能直到超时才返回 False。True 只允许开始新一轮，
不能当作回答已就绪。超时或预算耗尽返回 ("pending", None)。最后一次查询后不等待。

不自行推理、读库、休眠或轮询，回调异常原样传播。可见性由 probe 决定。
提示：类比 Go sync.Cond，想象查询和进入等待之间发生了一次广播。
复盘：通知序号、授权代次和证据版本分别解决什么问题？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .answer_delivery import Verdict

HOOK = "await_answer"
Outcome = tuple[str, Verdict | None]


def solve(budget: int, revision: Callable[[], int], probe: Callable[[], Outcome],
          wait_after: Callable[[int], bool]) -> Outcome:
    raise NotImplementedError("TODO LAB-336")


def check():
    pending = ("pending", None)
    forbidden = Mock(side_effect=AssertionError("预算非法或耗尽时不能调用回调"))
    for budget in (True, False, -1, 1.5):
        try:
            solve(budget, forbidden, forbidden, forbidden)
        except ValueError:
            continue
        raise AssertionError("预算必须是非负整数")
    assert solve(0, forbidden, forbidden, forbidden) == pending
    for result in (("answered", ("symptom", (8,))), ("review", None), ("unavailable", None)):
        ops = Mock()
        ops.rev.side_effect = [0, 4, 17]
        ops.probe.side_effect = [pending, pending, result]
        ops.wait.side_effect = [True, True]
        assert solve(5, ops.rev, ops.probe, ops.wait) is result
        assert ops.mock_calls == [call.rev(), call.probe(), call.wait(0), call.rev(), call.probe(),
                                  call.wait(4), call.rev(), call.probe()]
    for budget, waits in ((1, []), (2, [True]), (5, [False])):
        ops = Mock()
        ops.rev.side_effect = [9, 15]
        ops.probe.return_value = pending
        ops.wait.side_effect = waits
        assert solve(budget, ops.rev, ops.probe, ops.wait) == pending
        assert ops.probe.call_count == ops.rev.call_count == (2 if budget == 2 else 1)
        assert ops.wait.call_args_list == ([call(9)] if waits else [])
    try:
        solve(2, lambda: 3, lambda: ("unknown", None), forbidden)
    except ValueError:
        pass
    else:
        raise AssertionError("未知状态不能触发等待")
    for name in ("rev", "probe", "wait"):
        ops = Mock()
        ops.probe.return_value = pending
        error = OSError(name)
        getattr(ops, name).side_effect = error
        try:
            solve(2, ops.rev, ops.probe, ops.wait)
        except OSError as exc:
            assert exc is error and getattr(ops, name).call_count == 1
        else:
            raise AssertionError("回调异常必须传播")
