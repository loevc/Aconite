"""LAB-123 · 按开始顺序调用，按写入顺序构建上下文。

plan 是合法的固定排期，key 唯一，输入可能乱序。按 start 递增访问每项，
同刻保留输入顺序。先调用 cancelled(item) 一次，返回 True 就跳过此项，
否则调用 invoke(item) 一次。它返回 Event 或 None，后者代表结果已丢弃。
只返回有 Event 的作业 key 元组，按 write 递增，平局按调用顺序。
跳过的时间槽保持空闲，不重排后续开始时刻。两个回调使用离线时间线。
提示　类比 Java 异步批处理，提交顺序与消费者收到事件的顺序可能不同。
复盘　如果先按写入时刻排序再发起调用，工具审计日志会怎样变化？
"""

from collections.abc import Callable

from .runtime import Event
from .scheduler import Job
from .withdrawal import Delivery

HOOK = "replay_writes"


def solve(plan: tuple[Delivery, ...], cancelled: Callable[[Delivery], bool],
          invoke: Callable[[Delivery], Event | None]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-123")


def check():
    trace = []

    def cancelled(item):
        trace.append("?" + item.job.key)
        return item.job.key == "x"

    def invoke(item):
        trace.append("!" + item.job.key)
        return None if item.job.key == "b" else Event("disk", "100%")

    plan = tuple(Delivery(Job(key, "X", "disk", 0, 10, 1), start, write)
                 for key, start, write in (("a", 4, 8), ("b", 2, 5), ("z", 0, 8),
                                            ("x", 1, 2), ("c", 3, 6), ("d", 3, 6)))
    assert solve((), cancelled, invoke) == ()
    assert solve(plan, cancelled, invoke) == ("c", "d", "z", "a"), "按写入时刻排列可见作业"
    assert trace == ["?z", "!z", "?x", "?b", "!b", "?c", "!c", "?d", "!d", "?a", "!a"]
