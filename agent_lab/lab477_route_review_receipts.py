"""LAB-477 两轮都使用任务 2，怎样从共享队列取回本轮的结算消息？

inbox 是调用方持有的 deque，每项为 (轮次, 任务编号, 状态, 累计费用)。
同一轮内按到达顺序交给 LAB-476，保留重复记录。capacity 是非负整数，
限制所有轮次合计能暂存多少条消息。返回一个可反复调用的 pull(epoch)
函数。构造函数不读队列。调用方可在两次取消息之间向队尾追加回执。

每次优先取目标轮次最早的暂存消息。没有时从共享队首开始，遇到
其他轮次就在有空间时暂存，遇到目标消息立即交付，不再继续读取。
每次只交付一条，返回 ("ready", (任务编号, 状态, 累计费用))。
若队首属于其他轮次且暂存已满，保留该消息和后续消息，返回
("blocked", 队首轮次)。即使已满也可直接交付目标队首。
共享队列耗尽且没有目标缓存时返回 ("empty", None)，之后仍可再取。

只允许查看队首和 popleft，不能跳读、回填或丢弃消息。暂存额外空间
O(capacity)，空的轮次队列也要回收。无需完成 LAB-476。
提示　类比 Go 服务里从共享通道按请求分发回执。思考如何同时保持
每轮顺序与全局容量。复盘　谁应该在 blocked 后获得下一次消费机会？
"""

from collections import deque
from collections.abc import Callable

HOOK = "route_review_receipts"
Message = tuple[int, int, str, int]
Result = tuple[str, tuple[int, str, int] | int | None]


def solve(inbox: deque[Message], capacity: int) -> Callable[[int], Result]:
    raise NotImplementedError("TODO LAB-477")


def check():
    a = (1, 2, "running", 3)
    b = (2, 2, "done", 4)
    c = (3, 2, "cancelled", 1)
    d = (1, 2, "done", 5)
    inbox = deque((a, b, c, d))
    pull = solve(inbox, 2)
    assert tuple(inbox) == (a, b, c, d)
    assert pull(4) == ("blocked", 3)
    assert tuple(inbox) == (c, d)
    assert pull(1) == ("ready", a[1:])
    assert tuple(inbox) == (c, d)
    assert pull(1) == ("ready", d[1:])
    assert not inbox and pull(1) == ("empty", None)
    inbox.extend((b, a, d))
    assert pull(1) == ("blocked", 2)
    assert pull(2) == ("ready", b[1:]) and len(inbox) == 3
    assert pull(2) == ("ready", b[1:]) and len(inbox) == 2
    assert pull(3) == ("ready", c[1:])
    assert pull(4) == ("empty", None)
    assert pull(1) == ("ready", a[1:])
    assert pull(1) == ("ready", d[1:])
    empty = deque()
    direct = solve(empty, 0)
    assert direct(1) == ("empty", None)
    empty.append(c)
    assert direct(1) == ("blocked", 3) and empty[0] == c
    assert direct(3) == ("ready", c[1:]) and not empty
