"""LAB-479 每个时间片只能尝试一次，怎样避免空队列让 Agent 永久忙等？

返回可反复调用的 tick(version)。waiting 为初始等待顺序，轮次互异，
每轮只申请一条回执。version 是非递减的外部变更序号，新消息到达或
其他消费者释放空间时递增。一次 tick 内无外部变化。

step(order) 执行 LAB-478 的一次尝试，返回 (交付元组, 新等待顺序)。
交付元组为空或仅含 (轮次, 回执)。无交付时尝试的是原队首，即使
返回的新队首不同。新顺序已处理轮转和阻塞，必须原样沿用。

每次 tick 返回 (状态, 本次交付元组, 当前等待顺序)。规则如下。
1. 没有等待者时返回 done，之后也不再调用 step。
2. 外部版本变化后丢弃旧的无进展记录，保持等待顺序。若同一版本下
   自上次交付以来每个等待者都已尝试且无交付，返回 parked，不调用 step。
3. 否则恰好执行一次 step。成功交付会释放空间，清空全部无进展记录。
   根据更新后的状态返回 done、parked 或 runnable，优先级依次降低。
   刚好尝试完最后一个等待者且全都无进展时，本次就返回 parked。

提示　类比 Go 事件循环跨时间片保存的状态。区分外部事件和内部交付，
思考它们分别让哪些判断失效。无需完成 LAB-478。复盘　若决定休眠
后、登记唤醒之前恰好来了消息，如何防止错过通知？
"""

from collections.abc import Callable

HOOK = "resume_receipt_poll"
Order = tuple[int, ...]
Delivered = tuple[tuple[int, tuple[int, str, int]], ...]
Step = Callable[[Order], tuple[Delivered, Order]]


def solve(waiting: Order, step: Step) -> Callable[[int], tuple[str, Delivered, Order]]:
    raise NotImplementedError("TODO LAB-479")


def check():
    def forbidden(order):
        raise AssertionError("无等待者时不再读取")

    assert solve((), forbidden)(0) == ("done", (), ())
    a = ((8, (2, "running", 3)),)
    b = ((9, (2, "done", 4)),)
    script = iter((
        ((9, 8), (), (8, 9)), ((8, 9), (), (9, 8)),
        ((9, 8), (), (8, 9)), ((8, 9), a, (9,)), ((9,), b, ()),
    ))

    def step(order):
        row = next(script, None)
        assert row and row[0] == order
        return row[1:]

    tick = solve((9, 8), step)
    assert tick(0) == ("runnable", (), (8, 9))
    assert tick(0) == ("parked", (), (9, 8))
    assert tick(0) == ("parked", (), (9, 8))
    assert tick(7) == ("runnable", (), (8, 9))
    assert tick(7) == ("runnable", a, (9,))
    assert tick(7) == ("done", b, ())
    assert tick(8) == ("done", (), ())
    assert next(script, None) is None
    script = iter((((9, 8), (), (8, 9)), ((8, 9), (), (9, 8)), ((9, 8), (), (8, 9))))
    tick = solve((9, 8), step)
    assert tick(1) == ("runnable", (), (8, 9))
    assert tick(2) == ("runnable", (), (9, 8))
    assert tick(2) == ("parked", (), (8, 9))
    assert next(script, None) is None
