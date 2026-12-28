"""LAB-316 等待结束后，谁负责清理尚未结束的结果查询？

类比 Java Future.cancel(false) 和 try/finally。这里的 Future 表示只读补查，
detach 释放本地回执订阅。二者都不能撤销原始工具操作。

调用 start() 一次取得 QueryHandle。获取失败时原样抛出，不能调用 watch。
将句柄的 wait_until 原样交给 watch 一次，由 LAB-315 控制等待和结算。
无论 watch 返回什么或抛出什么，退出时检查 future.done()。尚未完成才尝试
future.cancel() 一次，即使返回 False 也不要重试或阻塞。随后总要 detach() 一次。
本题保证清理操作不抛异常。保留 watch 的原返回值或原异常，禁止重发查询。

提示：把订阅的生命周期画在等待窗口外面。done() 和 cancel() 之间也可能发生竞争。
复盘：为什么看到 expired 仍不能推断 Future 是否已经完成？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .wake_workers import Arrival, QueryHandle

HOOK = "scope_query"


def solve(start: Callable[[], QueryHandle],
          watch: Callable[[Callable[[int], Arrival | None]], str]) -> str:
    raise NotImplementedError("TODO LAB-316")


def check():
    error = OSError("无法订阅")
    start = Mock(side_effect=error)
    watch = Mock()
    try:
        solve(start, watch)
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("不能吞掉订阅异常")
    start.assert_called_once_with()
    watch.assert_not_called()

    for done, cancelled, result in ((True, False, "expired"), (False, True, "expired"),
                                    (False, False, "fenced"), (True, False, "mismatch"),
                                    (False, False, TimeoutError()), (True, False, OSError())):
        ops = Mock()
        ops.start.return_value = QueryHandle(ops.future, ops.wait, ops.detach)
        ops.future.done.return_value = done
        ops.future.cancel.return_value = cancelled
        ops.watch.side_effect = [result]
        try:
            value = solve(ops.start, ops.watch)
        except OSError as exc:
            assert exc is result
        else:
            assert isinstance(result, str) and value == result
        expected = [call.start(), call.watch(ops.wait), call.future.done()]
        if not done:
            expected.append(call.future.cancel())
        assert ops.mock_calls == [*expected, call.detach()], ops.mock_calls
