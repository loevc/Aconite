"""LAB-318 补查积压时，怎样让调度器随时停下并从断点继续？

单线程调度器独占 ready 双端队列和 active 字典。输入租约互不重复，且未在
active 中登记。本轮 now 固定，now 和 budget 都要先验证为非负整数，排除 bool，
否则抛 ValueError。budget 是本轮最多检查的队首数量，过期项也占一次。

按 FIFO 检查队首。到期（expires <= now）只移除本地快照，不提交或修改数据库。
有效项调用一次 admit(lease)，它封装了 LAB-317。若返回 None，立刻返回 "busy"，
当前项留在队首，禁止跳过或原地重试。若抛错，保留当前及后续项，原样抛出。
成功时将原句柄登记到 active[lease]，移除队首，再处理下一项。已取得的句柄
即使已经完成也留给等待者接管。之前的成功不能因后续失败而回滚。

队列清空返回 "empty"，还有剩余且检查次数用完返回 "yield"。最后一次检查
遭拒仍返回 "busy"。禁止等待、释放、取消、重排或复制整个队列。

提示：对比 Java ArrayDeque 的 peekFirst 和 pollFirst，哪一步之后才能移除？
复盘：若每次只给成功发出的查询计数，大量过期项会怎样影响 Agent 主循环？
"""

from collections import deque
from collections.abc import Callable
from concurrent.futures import Future
from dataclasses import replace
from unittest.mock import Mock, call

from .evidence_journal import PROBE_INTENT
from .wake_workers import QueryHandle, WakeLease

HOOK = "dispatch_queries"


def solve(ready: deque[WakeLease], active: dict[WakeLease, QueryHandle], now: int, budget: int,
          admit: Callable[[WakeLease], QueryHandle | None]) -> str:
    raise NotImplementedError("TODO LAB-318")


def check():
    a, b, c, d = (WakeLease(replace(PROBE_INTENT, token=t), "甲", 1, end)
                  for t, end in zip("abcd", (31, 32, 33, 40)))
    first = QueryHandle(Future(), Mock(), Mock())
    second = QueryHandle(Future(), Mock(), Mock())
    first.future.cancel()
    ready, active = deque([a, b, c, d]), {}
    forbidden = Mock(side_effect=AssertionError("不应申请名额"))
    for now, budget in ((-1, 2), (True, 2), (1.5, 2), (32, -1), (32, False), (32, 2.0)):
        try:
            solve(ready, active, now, budget, forbidden)
        except ValueError:
            continue
        raise AssertionError("非法参数")
    assert solve(ready, active, 32, 0, forbidden) == "yield"
    assert list(ready) == [a, b, c, d] and not active
    assert solve(ready, active, 32, 2, forbidden) == "yield"
    assert list(ready) == [c, d] and not active
    admit = Mock(side_effect=[first, None, second])
    assert solve(ready, active, 32, 2, admit) == "busy"
    assert list(ready) == [d] and active == {c: first} and active[c] is first
    assert solve(ready, active, 33, 1, admit) == "empty"
    assert not ready and active == {c: first, d: second} and active[d] is second
    assert admit.call_args_list == [call(c), call(d), call(d)]
    assert solve(ready, active, 33, 0, forbidden) == "empty"
    error = OSError("启动失败")
    ready, active = deque([a, b, c, d]), {}
    admit = Mock(side_effect=[second, error])
    try:
        solve(ready, active, 31, 4, admit)
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("启动异常必须传播")
    assert list(ready) == [c, d] and active == {b: second}
    assert admit.call_args_list == [call(b), call(c)]
    assert not second.future.done()
    for handle in (first, second):
        handle.wait_until.assert_not_called()
        handle.detach.assert_not_called()
