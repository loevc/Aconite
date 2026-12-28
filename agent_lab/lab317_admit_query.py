"""LAB-317 一条只读补查占用一个并发名额，订阅退出时能还吗？

为 LAB-316 提供受限的 start。每次调用先执行一次非阻塞 reserve()。
拒绝时返回 None，外层调度器稍后再试，不启动也不归还。申请抛错则原样传播。
成功后调用 launch() 一次。启动抛错说明没有后台任务，立即归还并原样抛出。

启动成功时返回原 QueryHandle。名额由后台 Future 持有直到成功、失败或取消，
每种终态都恰好调用一次 release()。Future 在注册回调前可能已完成。
不等待结果，不重试，不取消，不调用 detach。假定回调注册和 release 不抛错。

提示：类比 Java CompletableFuture.whenComplete，研究 Future.add_done_callback
何时执行、接收几个参数。避免先判断 done() 再分开处理两种路径。
复盘：如果把 release 放在等待者的 finally 中，会怎样突破并发上限？
"""

from collections.abc import Callable
from concurrent.futures import Future
from unittest.mock import Mock, call

from .evidence_journal import PROBE_RESULT
from .wake_workers import QueryHandle

HOOK = "admit_query"


def solve(reserve: Callable[[], bool], release: Callable[[], None],
          launch: Callable[[], QueryHandle]) -> QueryHandle | None:
    raise NotImplementedError("TODO LAB-317")


def check():
    ops = Mock()
    ops.reserve.return_value = False
    assert solve(ops.reserve, ops.release, ops.launch) is None
    assert ops.mock_calls == [call.reserve()]
    for step in ("reserve", "launch"):
        ops = Mock()
        ops.reserve.return_value = True
        failure = RuntimeError(step)
        getattr(ops, step).side_effect = failure
        try:
            solve(ops.reserve, ops.release, ops.launch)
        except RuntimeError as exc:
            assert exc is failure
        else:
            raise AssertionError("异常必须传回调用方")
        expected = [call.reserve()] if step == "reserve" else [call.reserve(), call.launch(), call.release()]
        assert ops.mock_calls == expected

    class NoWait(Future):
        def result(self, timeout=None):
            raise AssertionError("限流层不能读取结果")

        def exception(self, timeout=None):
            raise AssertionError("限流层不能等待异常")

    for state in ("ready", "success", "failed", "cancelled"):
        ops = Mock()
        job = NoWait()
        if state == "ready":
            job.set_result(PROBE_RESULT)
        handle = QueryHandle(job, ops.wait, ops.detach)
        ops.reserve.return_value = True
        ops.launch.return_value = handle
        assert solve(ops.reserve, ops.release, ops.launch) is handle
        if state != "ready":
            assert not job.done() and ops.mock_calls == [call.reserve(), call.launch()]
            if state == "failed":
                job.set_exception(OSError("断线"))
            elif state == "cancelled":
                assert job.cancel()
            else:
                job.set_result(PROBE_RESULT)
        assert ops.mock_calls == [call.reserve(), call.launch(), call.release()]
