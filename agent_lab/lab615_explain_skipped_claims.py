"""LAB-615 两条前置都跳过了，背后有几个不同的复核失败点？

rows 是一次性报告行流，每项为 (原始编号, 前置行号元组)。行号从
0 开始，原始编号唯一，引用合法且无环。results 是按计划顺序给出
的有效复核结果流，每项为 (原始编号, 状态)，每个任务只出现一次。
前置或已先返回，或无需复核且已确认。无需完成 LAB-614。

"passed" 表示通过，"failed" 表示本项送审后未通过，"skipped"
表示因至少一个前置未通过或被跳过而没有送审。对每个 skipped，
沿所有未通过的前置分支追到真正返回 failed 的原始编号。同一失败
经不同路径抵达只计一次。只解释本轮阻断原因，不推断数据库病因。

按 results 中跳过项的出现顺序返回 (跳过项原始编号, 失败样本元组)
组成的元组。只有一个不同失败点时列出它，有多个时只列出编号最小
的两个，按升序排列。两个样本表示至少两个，不能据此断言总数。

两条流只能各读一次。N 为输入总长度，目标期望时间和空间 O(N+1)。
提示　类比 Go 服务汇总分片的 Top-K。每个前置只保留两个不同的
最小编号，向下游合并时会不会漏掉全局前两名？
复盘　如果先截断再去重，共享一个失败点的两个分支会造成什么误判？
"""

from collections.abc import Iterable

HOOK = "explain_skipped_claims"
Row = tuple[int, tuple[int, ...]]


def solve(rows: Iterable[Row], results: Iterable[tuple[int, str]]) -> tuple[Row, ...]:
    raise NotImplementedError("TODO LAB-615")


def check():
    fail, skip, ok = "failed", "skipped", "passed"
    assert solve(iter(()), iter(())) == ()
    assert solve(iter(((4, ()), (9, ()))), iter(((9, fail), (4, ok)))) == ()
    assert solve(iter(((1, ()), (3, ()), (5, (0, 1)))),
                 iter(((1, ok), (3, fail), (5, skip)))) == ((5, (3,)),)
    rows = ((2, (3, 4, 5)), (4, ()), (7, ()), (8, (1, 6)), (9, (1, 2)),
            (12, (7,)), (20, ()), (30, ()), (40, (3, 4)), (50, (0, 8)))
    results = ((30, fail), (20, fail), (7, fail), (4, fail), (12, skip),
               (9, skip), (8, skip), (40, skip), (2, skip), (50, skip))
    assert solve(iter(rows), iter(results)) == (
        (12, (30,)), (9, (4, 7)), (8, (4, 20)), (40, (4, 7)), (2, (4, 7)), (50, (4, 7)))
    mixed = ((2, (1, 2, 4)), (5, (3,)), (8, (3,)), (11, ()), (15, ()))
    assert solve(iter(mixed), iter(((11, fail), (5, skip), (8, skip), (2, skip)))) == (
        (5, (11,)), (8, (11,)), (2, (11,)))
    chain = ((i, (i + 1,) if i < 2000 else ()) for i in range(2001))
    states = ((i, fail if i == 2000 else skip) for i in reversed(range(2001)))
    assert solve(chain, states) == tuple((i, (2000,)) for i in reversed(range(2000)))
