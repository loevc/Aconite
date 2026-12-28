"""LAB-279 多次补取时，如何避免向下游交付半批回复？

plan 是已验证的闭区间元组。按计划顺序对每段调用 fetch(span) 一次，立即将原始
回包交给 inspect(span, page) 一次。只有 accept 才能继续读取。遇到 partial、
reject 或 conflict 立即原样返回该状态，丢弃此前暂存的记录。未知状态抛 ValueError。
回调异常原样传播，不重试。所有段通过后才返回按读取顺序拼接的 ReplyEvent 元组，
保留段内原顺序及重复项，不含原缓存。空计划返回空元组。

提示：类比 Go 的批处理函数，明确哪些数据只在函数内部暂存，哪些能跨过返回边界。
复盘：整批不交付时，已经发生的读取是否还应扣除调用预算？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .localized_report import FIRST, GOOD_PAGE, WINDOW, RefillPage, ReplyEvent

HOOK = "collect_refills"
Span = tuple[int, int]


def solve(plan: tuple[Span, ...], fetch: Callable[[Span], RefillPage],
          inspect: Callable[[Span, RefillPage], str]) -> tuple[ReplyEvent, ...] | str:
    raise NotImplementedError("TODO LAB-279")


def check():
    one = (1, 1)
    page = RefillPage(one, (FIRST,), True)
    plan = (one, WINDOW)
    for statuses, expected in ((("accept", "accept"), (FIRST, *GOOD_PAGE.events)),
                               (("accept", "conflict"), "conflict"), (("reject",), "reject"),
                               (("partial",), "partial"), ((), ())):
        io = Mock()
        io.fetch.side_effect = (page, GOOD_PAGE)
        io.inspect.side_effect = statuses
        assert solve(plan if statuses else (), io.fetch, io.inspect) == expected
        calls = [call.fetch(one), call.inspect(one, page), call.fetch(WINDOW), call.inspect(WINDOW, GOOD_PAGE)]
        assert io.mock_calls == calls[:2 * len(statuses)]
    for source in ("fetch", "inspect", "unknown"):
        failure = RuntimeError("中断")
        fetch = Mock(side_effect=[failure] if source == "fetch" else [page])
        inspect = Mock(side_effect=[failure] if source == "inspect" else ["unexpected"])
        try:
            solve(plan, fetch, inspect)
        except (RuntimeError, ValueError) as error:
            assert isinstance(error, ValueError) if source == "unknown" else error is failure
            fetch.assert_called_once_with(one)
            assert inspect.call_count == int(source != "fetch")
            continue
        raise AssertionError("未知状态或回调异常必须中止补取")
