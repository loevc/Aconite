"""LAB-442 两枚令牌的请求在队首，后面一枚令牌的请求能先走吗？

queue 是按到达顺序排列的 (副本名, 费用) 元组，名称唯一，费用为 1 或 2。
桶容量至少为 2。protected 是上次被越过的队首名称或 None。两轮之间
请求可能取消，新请求只追加到队尾，名称不会复用。输入可信。

probe(cost) 是绑定本轮同一桶快照和时刻的纯函数，按 LAB-441 返回
(ready 或 wait, 试算后的桶状态, 唤醒时刻或 None)。只有最终返回的
试算结果才会生效。每种费用最多试算一次，队列为空时不试算。

返回 (选中的副本或 None, 剩余队列, 新保护对象或 None, 生效的试算结果或 None)。
1. 空队列返回 (None, (), None, None)。旧保护对象已离队时清除保护。
2. 队首能支付就选队首，清除保护。否则若队首未受保护，可让排在后面
   最早能支付的请求先走一次，并保护队首。选中时仅移除所选请求，
   其他顺序不变，返回所选费用的 ready 结果。
3. 没有选中时保留队列及仍有效的保护，返回队首的 wait 结果。不得因为
   仅仅等待过就新增保护。持续允许小请求插队会让双路补取长期停滞。

提示　类比 Go 服务里共享限流器的等待队列。把试算和实际扣费分开。
复盘　如果两个调度器同时拿到同一份桶快照，应如何避免重复发放额度？
"""

from collections.abc import Callable

HOOK = "share_restore_credit"
Queue = tuple[tuple[str, int], ...]
Decision = tuple[str, tuple[int, int, int], int | None]


def solve(queue: Queue, protected: str | None,
          probe: Callable[[int], Decision]) -> tuple[str | None, Queue, str | None, Decision | None]:
    raise NotImplementedError("TODO LAB-442")


def check():
    a, b, c, d = ("A", 2), ("B", 2), ("C", 1), ("D", 1)
    wait = ("wait", (5, 1, 0), 10)
    ready = ("ready", (5, 0, 0), None)
    calls = []

    def probe(cost):
        calls.append(cost)
        return {1: ready, 2: wait}[cost]

    assert solve((), "A", probe) == (None, (), None, None)
    assert not calls
    assert solve((a, b, c, d), None, probe) == ("C", (a, b, d), "A", ready)
    assert sorted(calls) == [1, 2]
    assert solve((a, b, d), "A", probe) == (None, (a, b, d), "A", wait)
    assert solve((b, d), "A", probe) == ("D", (b,), "B", ready)
    assert solve((a, b), None, probe) == (None, (a, b), None, wait)
    assert solve((c, a), None, probe) == ("C", (a,), None, ready)
    paid = ("ready", (10, 0, 0), None)
    assert solve((a, c), "A", lambda cost: paid) == ("A", (c,), None, paid)
    delays = {1: ("wait", (0, 0, 0), 5), 2: ("wait", (0, 0, 0), 10)}
    assert solve((a, c), None, delays.__getitem__) == (None, (a, c), None, delays[2])
