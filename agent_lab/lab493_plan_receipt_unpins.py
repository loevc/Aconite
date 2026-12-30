"""LAB-493 两个任务共用同一读者，先登记的任务先结束，能释放哪些块？

输入是单个 owner 的有序事件。每项为 (任务号, 请求块, 新增登记)。
请求块为元组时表示成功开始，新增登记是 LAB-492 的返回值，保证合法。
请求块可重复，按 (编号, 代次) 区分。请求块为 None 时表示结束，
此时新增登记为 ()。任务号仅在活跃期间唯一，结束后可复用。

每个事件对应一个释放元组，开始时为空。结束时按该任务首次请求顺序
列出当前可释放的块。一个块只有在本轮使用期间由某任务新增登记，
且最后一个需要它的任务已退出时才能释放。外部已有的登记始终保留。
释放立即生效。输入结束时任务可能仍在运行，不要强制清理。
返回所有释放元组组成的元组。重复开始活跃任务或结束未知任务抛
ValueError。无需操作数据库或完成 LAB-492。

提示　类比 Go 连接池中的共享资源。分别记录谁还需要块、谁有权释放。
避免每次退出都遍历全部活跃任务。复盘　为何不能为每个任务单独
defer 删除自己新增的登记？
"""

HOOK = "plan_receipt_unpins"
Block = tuple[int, int]
Batch = tuple[Block, ...]
Event = tuple[str, Batch | None, Batch]


def solve(events: tuple[Event, ...]) -> tuple[Batch, ...]:
    raise NotImplementedError("TODO LAB-493")


def check():
    a, b, c, d = (4, 2), (6, 3), (8, 3), (4, 3)
    assert solve(()) == ()
    events = (("x", (a, b, a, c), (a, b)), ("y", (c, b, a, b), ()),
              ("x", None, ()), ("z", (b,), ()), ("y", None, ()),
              ("z", None, ()), ("x", (d, c), (d,)), ("x", None, ()))
    assert solve(events) == ((), (), (), (), (a,), (b,), (), (d,))
    assert solve((("x", (a, b), (a, b)), ("y", (b, a, b), ()),
                  ("x", None, ()), ("y", None, ()))) == ((), (), (), (b, a))
    assert solve((("x", (a,), (a,)), ("x", None, ()), ("x", (a,), (a,)))) == ((), (a,), ())
    assert solve((("x", (), ()), ("x", None, ()))) == ((), ())
    for invalid in ((("x", None, ()),), (("x", (), ()), ("x", (b,), (b,)))):
        try:
            solve(invalid)
        except ValueError:
            continue
        raise AssertionError("任务生命周期不合法")
