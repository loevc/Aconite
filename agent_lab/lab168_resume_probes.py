"""LAB-168 · 让中断的 Agent 接着补查。

cursor 是重放后的状态。若有在途请求，调用 settle(cursor) 一次，以返回的
新状态为准。若仍在途，返回 None，不能选工具或发起补查。原本无在途请求
则跳过对账。对已就绪的状态调用 select(cursor) 一次，再将最新 known、
所选工具元组、最新 balance 按顺序交给 proceed 一次，原样返回报告。
即使工具为空或余额为零也要交给补查循环判断证据是否已足够。
任何异常直接传播。不能重置预算、丢弃新回执或再次执行已确认的工具。
提示　类比 Java 任务恢复的状态转换，注意每个回调读取的快照版本。
复盘　如果进程在收到回执后、写入日志前再次中断，哪条记录需要重放？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .continuation import Cursor, Entry
from .recheck import Probe

HOOK = "resume_probes"
Tools = tuple[Probe, ...]
Report = tuple[str, ...]


def solve(cursor: Cursor, settle: Callable[[Cursor], Cursor], select: Callable[[Cursor], Tools],
          proceed: Callable[[frozenset[str], Tools, int], Report]) -> Report | None:
    raise NotImplementedError("TODO LAB-168")


def check():
    spent = frozenset({"p"})
    waiting = Cursor(frozenset(), spent, 2, Entry("r", "p", None))
    ready = Cursor(frozenset({"a"}), spent, 2, None)
    empty = Cursor(frozenset(), spent, 0, None)
    tools = (Probe("q", 2, frozenset({"b"})),)
    for start, final, selected in ((waiting, waiting, ()), (waiting, ready, tools), (empty, empty, ())):
        trace = Mock()
        trace.settle.return_value = final
        trace.select.return_value = selected
        trace.proceed.return_value = ("原始报告",)
        result = solve(start, trace.settle, trace.select, trace.proceed)
        expected = [call.settle(start)] if start.pending else []
        if final.pending:
            assert result is None
        else:
            assert result == ("原始报告",)
            expected.extend([call.select(final), call.proceed(final.known, selected, final.balance)])
        assert trace.mock_calls == expected
    trace = Mock()
    trace.settle.side_effect = ValueError("冲突")
    try:
        solve(waiting, trace.settle, trace.select, trace.proceed)
    except ValueError:
        assert trace.mock_calls == [call.settle(waiting)]
        return
    raise AssertionError("冲突不能静默降级为等待")
