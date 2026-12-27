"""LAB-223 用一批预算推进搜索，保留最早证据。

cursor 已合法，offset 指向首个未试序号，total 是候选总数。witnesses 按写满数量升序
存放 (写满数量, 首次发现它的候选序号)，每个数量仅一条。budget 必须是非负 int，
排除 bool，非法时先抛 ValueError。按序逐个 probe，直到用完预算或抵达 total。
每次调用都计费。返回 None 代表不可行，返回 0 代表可行且没有写满的卷。
返回累计的 Cursor，不修改旧进度。probe 异常原样上抛，不发布半批进度。

提示：类比 Go 的分页消费，分清下一条偏移量和已收集的不同结果数。
复盘：一批跑完和拆成任意大小的批次，最后应该有哪些字段相同？
"""

from collections.abc import Callable

from .plan_scan import Cursor

HOOK = "scan_batch"


def solve(cursor: Cursor, total: int, budget: int, probe: Callable[[int], int | None]) -> Cursor:
    raise NotImplementedError("TODO LAB-223")


def check():
    calls = []

    def probe(i):
        calls.append(i)
        return (2, None, 0, 2, 1)[i]

    first = Cursor(2, ((2, 0),))
    done = Cursor(5, ((0, 2), (1, 4), (2, 0)))
    assert solve(Cursor(), 5, 0, probe) == Cursor() and not calls
    assert solve(Cursor(), 5, 2, probe) == first and calls == [0, 1]
    assert solve(first, 5, 8, probe) == done and calls == list(range(5))
    assert solve(done, 5, 1, probe) == done and calls == list(range(5))
    calls.clear()
    assert solve(Cursor(), 5, 5, probe) == done and calls == list(range(5))
    for bad in (-1, True, 1.5):
        try:
            solve(Cursor(), 0, bad, probe)
        except ValueError:
            continue
        raise AssertionError("需要拒绝非法预算")
    try:
        solve(Cursor(), 1, 1, lambda i: 1 // i)
    except ZeroDivisionError:
        return
    raise AssertionError("探测异常不能当作不可行")
