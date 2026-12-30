"""LAB-464 单次修订涉及百万张凭证，怎样边读边交付？

rows 是只读快照中的单次迭代器，每行是 (修订号, 凭证版本)，正常情况
按修订号升序、同一修订按写入顺序排列。limit 是正整数，表示每块行数上限。
本题直接接收游标，不依赖 LAB-463。空输入不产出任何块。

返回惰性迭代器，依次产出 (修订号, 凭证版本元组, 是否本修订最后一块)。
每块只含一个修订，保留重复和原序，尽量装满，不得产生空块。
恰好装满时也必须给出准确的布尔标记。下游只在末块处理成功后
推进修订游标，过早标记会导致恢复时跳过尚未处理的凭证。

调用 solve 时不得读取输入。每次产出时最多预读下一行，额外空间
为 O(limit)。若看到修订号回退，立即抛出 ValueError，不交付正在
判断边界的块。输入异常直接传播，不能把读取失败当作正常结束。

提示　类比 Go 的流式消费者。画出块刚好装满时，下一行属于同一修订、
属于另一修订和已经到达末尾三种情况。复盘　处理到一半崩溃后，
怎样避免重新读取同一修订时重复产生副作用？
"""

from collections.abc import Iterator

HOOK = "chunk_revisions"


def solve(rows: Iterator[tuple[int, int]], limit: int) -> Iterator[tuple[int, tuple[int, ...], bool]]:
    raise NotImplementedError("TODO LAB-464")


def check():
    source = ((4, 9), (4, 1), (4, 1), (4, 8), (7, 3), (10, 2))
    seen = []

    def read():
        for row in source:
            seen.append(row)
            yield row

    chunks = solve(read(), 2)
    assert iter(chunks) is chunks and not seen
    assert next(chunks) == (4, (9, 1), False)
    assert len(seen) == 3
    assert next(chunks) == (4, (1, 8), True)
    assert len(seen) == 5
    assert tuple(chunks) == ((7, (3,), True), (10, (2,), True))
    assert tuple(solve(iter(()), 1)) == ()
    assert tuple(solve(iter(source[:2]), 1)) == ((4, (9,), False), (4, (1,), True))
    assert tuple(solve(iter(source[:2]), 2)) == ((4, (9, 1), True),)
    assert tuple(solve(iter(source[:3]), 2)) == ((4, (9, 1), False), (4, (1,), True))

    def broken():
        yield 5, 3
        raise OSError("日志读取中断")

    for rows, error in ((iter(((5, 3), (4, 9))), ValueError), (broken(), OSError)):
        try:
            next(solve(rows, 1))
        except error:
            continue
        raise AssertionError("未确认边界就交付了当前块")
