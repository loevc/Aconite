"""LAB-370 批量补查中途超时，重启后还能知道哪些请求已经尝试过吗？

单发送者，selected 为同一虚拟时刻筛出的候选，可能重放。按原序处理，
跳过已在最新 attempted 中的编号，包括批内重复。每次调用 fetch(request)
前先把编号加入 attempted，用 save(checkpoint) 保存新的不可变检查点。
若 fetch 抛 TimeoutError，立即停止并返回刚保存的检查点，保留在途租约。

正常收到页时，调用 accept(当前 state, request_id, page) 得到新状态，保留
全部尝试编号，再 save 一次后才处理下一条。全部处理完返回最新检查点。
没有新请求时直接返回输入，不保存。除了 fetch 的 TimeoutError，所有异常
原样上抛，尤其注意 save 或 accept 也可能超时。禁止自动重试。

提示：类比 Java 消费者写入处理进度，画出两个保存点之间的崩溃窗口。
复盘：第一次保存刚成功就宕机，会牺牲什么？租约到期后如何恢复进展？
"""

from collections.abc import Callable
from dataclasses import replace
from unittest.mock import Mock

from .receipt_run import DispatchCheckpoint
from .report_receipts import PageLease, PageRequest, PageState, ReceiptPage

HOOK = "run_receipt_batch"


def solve(start: DispatchCheckpoint, selected: tuple[PageRequest, ...],
          save: Callable[[DispatchCheckpoint], None], fetch: Callable[[PageRequest], ReceiptPage],
          accept: Callable[[PageState, str, ReceiptPage], PageState]) -> DispatchCheckpoint:
    raise NotImplementedError("TODO LAB-370")


def check():
    a, b, c = tuple(PageRequest(name, PageLease("s", i, i + 1, 9))
                    for i, name in enumerate("ABC"))
    state = PageState("s", (a, b, c), ("A", "B", "C"), ())
    start = DispatchCheckpoint(state, frozenset({"A"}))
    marked = replace(start, attempted=frozenset({"A", "B"}))
    closed = replace(marked, state=replace(state, active=("A", "C")))
    final = replace(closed, attempted=frozenset({"A", "B", "C"}))
    page = ReceiptPage("s", 1, ())
    calls = []

    def fetch(request):
        calls.append(request)
        if request == c:
            raise TimeoutError
        return page

    accept = Mock(return_value=closed.state)
    assert solve(start, (a, b, b, c), calls.append, fetch, accept) == final
    assert calls == [marked, b, closed, final, c]
    accept.assert_called_once_with(state, "B", page)
    calls.clear()
    assert solve(final, (a, b, c), calls.append, fetch, accept) == final
    assert calls == []
    assert solve(start, (c, b), calls.append, fetch, accept) == replace(start, attempted=frozenset("AC"))
    assert len(calls) == 2 and calls[-1] == c
    finished = replace(final, state=replace(state, active=("A",)))
    accept = Mock(side_effect=[closed.state, finished.state])
    tail = ReceiptPage("s", 2, ())
    saved = []
    assert solve(start, (b, c), saved.append, Mock(side_effect=[page, tail]), accept) == finished
    assert saved == [marked, closed, final, finished]
    accept.assert_called_with(closed.state, "C", tail)
    for stage in ("before", "fetch", "accept", "after"):
        error = RuntimeError() if stage == "fetch" else TimeoutError()
        save = Mock(side_effect={"before": [error], "after": [None, error]}.get(stage))
        read = Mock(return_value=page, side_effect=error if stage == "fetch" else None)
        merge = Mock(return_value=closed.state, side_effect=error if stage == "accept" else None)
        try:
            solve(start, (b, c), save, read, merge)
        except Exception as exc:
            assert exc is error
            assert read.call_count == int(stage != "before")
            assert merge.call_count == int(stage in ("accept", "after"))
            assert save.call_count == (2 if stage == "after" else 1)
        else:
            raise AssertionError(f"{stage} 的异常必须上抛")
