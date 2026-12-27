"""LAB-148 · 接管一次多工具模型回合。

依次调用 prepare() 得到完整计划，dispatch(calls) 得到回包，
settle(calls, stream) 得到已核对结果，最后 resume(items) 得到报告。
每步恰好一次，参数与返回值原样传递。前三步任一步抛 ValueError 时立即
停止并返回 None。结果中有工具级错误仍必须完整交给模型，返回报告原文。
resume 的异常和前三步的其他异常向外传播。不要自动重试或自行补写报告。
提示　类比 Java 异常边界，区分协议拒绝、单次工具失败和模型本身出错。
复盘　工具已经执行但回包缺失时，直接重放整轮会怎样影响余额？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .dialogue import Call
from .multiplex import Answer, Packet

HOOK = "multi_turn"
Calls = tuple[Call, ...]
Packets = tuple[Packet, ...]
Answers = tuple[Answer, ...]


def solve(prepare: Callable[[], Calls], dispatch: Callable[[Calls], Packets],
          settle: Callable[[Calls, Packets], Answers], resume: Callable[[Answers], str]) -> str | None:
    raise NotImplementedError("TODO LAB-148")


def check():
    calls = (Call("b", "logs"), Call("a", "status"))
    stream = (Packet("a", 0, "done"), Packet("b", 0, "error", "timeout"))
    items = (Answer(calls[0], None, "timeout"), Answer(calls[1], "", None))
    expected = [call.prepare(), call.dispatch(calls), call.settle(calls, stream), call.resume(items)]
    for stop in (None, 0, 1, 2, 3):
        trace = Mock()
        hooks = trace.prepare, trace.dispatch, trace.settle, trace.resume
        for hook, value in zip(hooks, (calls, stream, items, " 原文 ")):
            hook.return_value = value
        if stop is not None:
            hooks[stop].side_effect = ValueError("中止")
        try:
            result = solve(*hooks)
        except ValueError:
            if stop != 3:
                raise
        else:
            assert stop != 3 and result == (" 原文 " if stop is None else None)
        assert trace.mock_calls == expected[:None if stop is None else stop + 1]
    try:
        solve(Mock(side_effect=RuntimeError("内部故障")), Mock(), Mock(), Mock())
    except RuntimeError:
        return
    raise AssertionError("不要吞掉内部故障")
