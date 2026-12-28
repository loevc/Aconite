"""LAB-319 后台完成通知能否安全地交给调度线程？

LAB-318 维护 active。后台线程通过 SimpleQueue 投递 Completion，唯一消费者是
当前调度线程。先验证 budget 为非负整数（排除 bool），否则抛 ValueError。
每轮最多按 FIFO 取出 budget 条通知，遇空立即结束，不阻塞、不回填、不扫描 active。

仅当租约键仍存在、登记的 QueryHandle 就是通知中的同一对象且 future.done()
为真，才移除该项，并把原通知按顺序收进返回的 tuple。失败、取消也属于完成。
重复、早到、已替换、旧代次通知都丢弃且消耗预算。早到后仍会有真实完成通知。
不得读取结果、取消、等待、释放订阅或结算。交接后由接收方负责处理。

提示：像 Go 中带 default 的 channel 接收，考虑 get_nowait 和 queue.Empty。
Java 的 == 与 equals 在这里对应哪两个 Python 运算符？
复盘：同一租约下重启查询时，只检查租约键为什么可能误删新查询？
"""

from concurrent.futures import Future
from dataclasses import replace
from queue import Empty, SimpleQueue
from unittest.mock import Mock

from .evidence_journal import PROBE_INTENT
from .wake_workers import Completion, CompletionInbox, QueryHandle, WakeLease

HOOK = "collect_queries"


def solve(active: dict[WakeLease, QueryHandle], mailbox: SimpleQueue[Completion],
          budget: int) -> tuple[Completion, ...]:
    raise NotImplementedError("TODO LAB-319")


def check():
    class Job(Future):
        def result(self, timeout=None):
            raise AssertionError("交接阶段不读取结果")

        exception = result

    mailbox = CompletionInbox()
    a = WakeLease(PROBE_INTENT, "甲", 2, 40)
    b = replace(a, worker="乙")
    forbidden = Mock(side_effect=AssertionError("不应等待或释放"))
    x, y = (QueryHandle(Job(), forbidden, forbidden) for _ in range(2))
    active = {a: x, b: y}
    y.future.cancel()
    second = Completion(b, y)
    for item in (Completion(a, x), Completion(replace(a, generation=1), y),
                 Completion(b, replace(y)), second, second):
        mailbox.put(item)
    for budget in (True, -1, 2.5):
        try:
            solve(active, mailbox, budget)
        except ValueError:
            continue
        raise AssertionError("非法预算")
    assert solve(active, mailbox, 0) == () and mailbox.qsize() == 5
    assert solve(active, mailbox, 3) == () and mailbox.qsize() == 2
    assert active == {a: x, b: y} and not x.future.done()
    x.future.set_exception(OSError("断线"))
    first = Completion(a, x)
    mailbox.put(first)
    batch = solve(active, mailbox, 8)
    assert batch == (second, first) and batch[0] is second and batch[1] is first
    assert not active and mailbox.empty()
    assert solve(active, mailbox, 1) == ()
