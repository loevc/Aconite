"""LAB-481 两个消费者都被唤醒，慢消费者要读的回执还在吗？

ReceiptRing 的生产者见 context_checkpoint。容量固定且为正，版本从 1
连续增长。每个槽保存 (版本, 回执)，回执是不可变元组。满后覆盖最旧
版本。after 是本消费者已经处理的最后版本，初始为 0，limit 为正。

在 ring.signal.changed 的同一临界区里读取 ring.signal.version、
ring.signal.closed 和 ring.slots。按以下
优先级返回 (状态, 本次看到的最新版本, 条目元组)。不得移动共享游标、
清空槽位或等待通知。每个消费者自行保存最后实际处理的版本。

1. after 大于最新版本，返回 future 和空条目。
2. 下一条应读的版本已经被覆盖，返回 gap 和空条目，交由调用方补缺。
3. 仍有未读回执，返回 data，按版本升序从 after 之后最多取 limit 条，
   包含版本号。即使已关闭也优先交付。返回的快照不受后续覆盖影响。
4. 追平后，若已关闭返回 closed，否则返回 idle，条目均为空。

耗时与实际返回条数加一成正比。提示　类比 Java 环形队列，把版本号
和物理槽号分别画一行，注意恰好能读最旧记录的边界。无需完成 LAB-480。
复盘　如果先读取最新版本再加锁复制槽位，中间发生覆盖会怎样？
"""

from .context_checkpoint import ReceiptRing

HOOK = "read_receipt_ring"
Entry = tuple[int, tuple[int, str, int]]


def solve(ring: ReceiptRing, after: int, limit: int) -> tuple[str, int, tuple[Entry, ...]]:
    raise NotImplementedError("TODO LAB-481")


def check():
    ring = ReceiptRing(3)
    class GuardedSlots(list):
        def __getitem__(self, index):
            ring.signal.changed.notify(0)  # 未持有条件锁时抛出 RuntimeError
            return super().__getitem__(index)

    ring.slots = GuardedSlots(ring.slots)
    assert solve(ring, 0, 2) == ("idle", 0, ())
    assert solve(ring, 1, 2) == ("future", 0, ())
    rows = tuple((i, (2, "running", i)) for i in range(1, 8))
    for _, receipt in rows[:4]:
        ring.append(receipt)
    first = solve(ring, 1, 2)
    assert first == ("data", 4, rows[1:3])
    assert solve(ring, 1, 10) == ("data", 4, rows[1:4])
    assert solve(ring, 0, 1) == ("gap", 4, ())
    assert solve(ring, 3, 1) == ("data", 4, rows[3:4])
    assert solve(ring, 4, 1) == ("idle", 4, ())
    for _, receipt in rows[4:]:
        ring.append(receipt)
    ring.close()
    assert first == ("data", 4, rows[1:3])
    assert solve(ring, 3, 3) == ("gap", 7, ())
    assert solve(ring, 4, 9) == ("data", 7, rows[4:])
    assert solve(ring, 7, 1) == ("closed", 7, ())
    assert solve(ring, 8, 1) == ("future", 7, ())
    single = ReceiptRing(1)
    single.append(rows[0][1])
    single.append(rows[1][1])
    assert solve(single, 1, 1) == ("data", 2, rows[1:2])
