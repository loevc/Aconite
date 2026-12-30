"""LAB-482 慢消费者回查归档时，内存里剩下的回执也可能被覆盖，怎么办？

LAB-481 已报告 gap。消费者处理到 after，发现缺口时最新版本是 head，
环形容量为 capacity，保证 0 <= after < head - capacity 且容量为正。
本次只恢复 (after, head]，新到回执留给下次。版本从 1 连续增长。

返回 (状态, 条目元组)。每个条目为 (版本, 回执)。先调用一次
read(游标, 条数)，按 LAB-481 接口复制当时尚存的整段，游标是
最旧保留版本的前一版，条数为容量。返回 (状态, 最新版本, 条目元组)。
如果又遇到 gap，返回 ("retry", ())，不读归档。正常 data 保证
完整覆盖所请求区间。回调不会产生其他状态。

复制成功后调用一次 archive(首版本, 尾版本)，两个端点均包含。
从 after 的下一版开始，补齐缺口并多读一条，与内存首条交叉核对。
归档回调返回单次迭代器。若版本缺失、越界、乱序或重复，返回
("incomplete", ())。版本序列完整但重叠回执不同，返回 ("conflict", ())。
成功返回 ("ok", 按版本升序合并且重叠条目只出现一次的元组)。
失败时不得交付部分数据，回调异常原样传播。无需完成 LAB-481。

提示　类比 Go 消费者从持久日志切回实时流。画出两段的闭区间，
标出唯一重叠版本。复盘　仅核对一个重叠点，能证明所有历史都正确吗？
"""

from collections.abc import Callable, Iterator

HOOK = "bridge_receipt_gap"
Entry = tuple[int, tuple[int, str, int]]
Read = Callable[[int, int], tuple[str, int, tuple[Entry, ...]]]
Archive = Callable[[int, int], Iterator[Entry]]


def solve(after: int, head: int, capacity: int, read: Read,
          archive: Archive) -> tuple[str, tuple[Entry, ...]]:
    raise NotImplementedError("TODO LAB-482")


def check():
    rows = tuple((v, (2, "running", v)) for v in range(1, 7))

    def run(saved, expected, moved=False):
        calls = []

        def read(cursor, count):
            calls.append(("ring", cursor, count))
            return ("gap", 7, ()) if moved else ("data", 6, rows[3:])

        def archive(first, last):
            calls.append(("archive", first, last))
            return iter(saved)

        assert solve(1, 6, 3, read, archive) == expected
        assert calls == ([("ring", 3, 3)] if moved else [("ring", 3, 3), ("archive", 2, 4)])

    run((), ("retry", ()), True)
    run(rows[1:4], ("ok", rows[1:]))
    bad = (4, (2, "done", 4))
    run((*rows[1:3], bad), ("conflict", ()))
    for saved in ((), rows[:4], rows[1:3], rows[1:5], (rows[1], rows[3]),
                  (rows[2], rows[1], rows[3]), (rows[1], rows[1], rows[3]),
                  (*rows[1:3], bad, rows[4])):
        run(saved, ("incomplete", ()))
    assert solve(0, 2, 1, lambda *_: ("data", 2, rows[1:2]),
                 lambda *_: iter(rows[:2])) == ("ok", rows[:2])
