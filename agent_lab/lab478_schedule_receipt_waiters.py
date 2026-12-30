"""LAB-478 一个轮次被队首挡住，调度器应立即停止还是换人读取？

waiting 是按登记顺序排列的轮次元组，元素互异，每轮只申请一条回执。
pull(epoch) 遵循 LAB-477，返回 ("ready", 回执)、("blocked", 队首轮次)
或 ("empty", None)。本次调度期间无新消息、无其他消费者，暂存区
可能已有记录。只有登记且尚未满足的轮次可以调用 pull。

从等待队首取一个轮次，每次调用消耗一次预算。ready 时交付并移除
该轮次。若 blocked 指向另一名仍在等待的轮次，把它提到最前面，
原请求紧随其后，其他人相对顺序不变。此时被提到前面的轮次必能
取到自己的回执。若队首轮次不在等待名单，或返回 empty，将本次
请求移到队尾，继续尝试其他人，他们可能正好能释放暂存空间。

全部满足、用完非负预算 limit 或自上次交付起全部剩余轮次均已尝试
且无进展时立即停止。返回 (按交付顺序排列的 (轮次, 回执) 元组,
当前等待顺序元组)。即使最后一次调用耗尽预算，也要应用顺序变更。
不要代领缺席轮次的回执。无需完成 LAB-477。

提示　类比 Go 事件循环。分别记录下一个该唤醒谁，以及哪些轮次
已经尝试过。一次成功交付会改变之前被阻塞的请求所处的环境。
复盘　若预算总为 1，丢弃本次返回的等待顺序会导致什么问题？
"""

from collections.abc import Callable

HOOK = "schedule_receipt_waiters"
Receipt = tuple[int, str, int]
Pull = Callable[[int], tuple[str, Receipt | int | None]]


def solve(waiting: tuple[int, ...], limit: int, pull: Pull) -> tuple[
        tuple[tuple[int, Receipt], ...], tuple[int, ...]]:
    raise NotImplementedError("TODO LAB-478")


def check():
    a = (2, "running", 3)
    b = (2, "done", 4)

    def run(waiting, limit, script, expected):
        steps = iter(script)

        def pull(epoch):
            step = next(steps, None)
            assert step and step[0] == epoch, (epoch, step)
            return step[1:]

        assert solve(waiting, limit, pull) == expected
        assert next(steps, None) is None

    run((), 3, [], ((), ()))
    run((9,), 0, [], ((), (9,)))
    run((9, 7, 8), 1, [(9, "blocked", 8)], ((), (8, 9, 7)))
    run((9, 7, 8), 3, [(9, "blocked", 8), (8, "ready", a), (9, "ready", b)],
        (((8, a), (9, b)), (7,)))
    run((9, 8), 9, [(9, "blocked", 6), (8, "ready", a), (9, "ready", b)],
        (((8, a), (9, b)), ()))
    run((9, 8), 9, [(9, "empty", None), (8, "ready", a), (9, "empty", None)],
        (((8, a),), (9,)))
    run((9, 8), 100, [(9, "blocked", 6), (8, "blocked", 6)], ((), (9, 8)))
    run((9, 8, 7), 100, [(9, "empty", None), (8, "empty", None), (7, "empty", None)],
        ((), (9, 8, 7)))
