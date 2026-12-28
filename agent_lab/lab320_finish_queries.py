"""LAB-320 同一批 Future 有成功、异常和取消，结算写到一半失败怎么办？

pending 是 LAB-319 已交接的有限批次，所有 Future 都已完成。按队首顺序处理，
直到清空，原地追加到 reports，函数返回 None。每项只产生一个 (lease, status)。

* 真正被取消的 Future 记 "cancelled"。查询自身以普通 Exception 失败记 "failed"，
  包括任务主动抛出的 CancelledError。两者都不调用 commit，不能凭空生成工具结果。
* 成功项调用一次 commit(lease, reply)，原样记录其返回值，包括 "fenced"。
  该回调负责在当前事务复核租约。它抛出的异常必须原样传播，不能当作查询失败。
* 每项取得确定状态后追加报告、移除队首、调用一次该句柄的 detach()，再继续。
  未取得状态时保留本项和后续项，不释放它们，前面已处理的项不回滚。
  不吞 BaseException 中的中断信号。detach 保证不抛错。禁止重发查询。

提示：比较 Java 中 Future.get 与数据库事务各自的异常边界。先找出谁拥有重试权。
复盘：进程内队列可以跨一次事务回滚保留什么？进程崩溃后还需要什么持久化证据？
"""

from collections import deque
from collections.abc import Callable
from concurrent.futures import CancelledError, Future
from dataclasses import replace
from unittest.mock import Mock, call

from .evidence_journal import PROBE_INTENT, PROBE_RESULT, CallResult
from .wake_workers import Completion, QueryHandle, WakeLease

HOOK = "finish_queries"


def solve(pending: deque[Completion], reports: list[tuple[WakeLease, str]],
          commit: Callable[[WakeLease, CallResult], str]) -> None:
    raise NotImplementedError("TODO LAB-320")


def check():
    ops = Mock()
    entries = []
    for n in range(6):
        lease = WakeLease(replace(PROBE_INTENT, token=str(n)), "甲", 1, 40)
        job = Future()
        if n == 0:
            job.cancel()
        elif n in (1, 2):
            job.set_exception(CancelledError() if n == 1 else OSError("读取失败"))
        else:
            job.set_result(replace(PROBE_RESULT, token=str(n)))
        entries.append(Completion(lease, QueryHandle(job, ops.wait, lambda i=n: ops.detach(i))))
    pending = deque(entries)
    reports = [(entries[0].lease, "previous")]
    failure = OSError("写入失败")
    ops.commit.side_effect = ["fenced", failure, "settled", "mismatch"]
    try:
        solve(pending, reports, ops.commit)
    except OSError as exc:
        assert exc is failure
    else:
        raise AssertionError("写入异常应交还调用方")
    prefix = [(entries[0].lease, "previous")] + [
        (entries[i].lease, state) for i, state in enumerate(("cancelled", "failed", "failed", "fenced"))]
    assert reports == prefix and list(pending) == entries[4:]
    writes = [call.commit(e.lease, e.handle.future.result()) for e in entries[3:]]
    before = [call.detach(0), call.detach(1), call.detach(2), writes[0], call.detach(3), writes[1]]
    assert ops.mock_calls == before
    assert solve(pending, reports, ops.commit) is None
    assert solve(pending, reports, ops.commit) is None
    assert not pending and reports == prefix + [(entries[4].lease, "settled"), (entries[5].lease, "mismatch")]
    assert ops.mock_calls == before + [writes[1], call.detach(4), writes[2], call.detach(5)]
    signal = KeyboardInterrupt()
    job = Future()
    job.set_exception(signal)
    item = Completion(entries[0].lease, QueryHandle(job, ops.wait, Mock()))
    pending.append(item)
    try:
        solve(pending, reports, ops.commit)
    except KeyboardInterrupt as exc:
        assert exc is signal
    else:
        raise AssertionError("不能吞掉中断信号")
    assert list(pending) == [item]
    item.handle.detach.assert_not_called()
