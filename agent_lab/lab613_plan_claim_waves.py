"""LAB-613 报告修订后，怎样分批复核，避免同批读取尚未确认的结果？

rows 是新版报告的一次性行流，每行 (原始编号, 本版前置行号元组)。
原始编号严格递增，可有空缺。行号从 0 连续编号，可向后引用。
引用合法、无重复、无环。changes 是与报告一致的四元组，依次为
新增、移除、直接改引、间接受影响的原始编号升序元组，互不重叠。
无需完成 LAB-612。这里只排计划，假设每批在批末全部通过。

新增、直接改引、间接受影响的结论都要复核一次。未变结论沿用
已有结果，移除的结论不进队列。每批开始时，从全部前置都已确认
的待复核结论中按原始编号从小到大取满 slots 个，不足则全部取出。
同批不传递结果。上批未选中的结论与新就绪结论一起重新竞争。
slots 是正整数。返回按执行顺序排列的批次元组，每批是原始编号
元组，不留空批。遵循上述优先级，不要求全局最少批次。

输入总长度 N，待复核数 R，目标时间 O(N+1+R log(R+1))，
空间 O(N+1)。提示　类比 Java 线程池配合批次屏障。用小根堆
管理已就绪任务，思考何时才能扣减后继的剩余依赖数。
复盘　若每弹出一个任务就释放其后继，会破坏什么约束？
"""

from collections.abc import Iterable

HOOK = "plan_claim_waves"
Ids = tuple[int, ...]
Row = tuple[int, Ids]


def solve(
    rows: Iterable[Row], changes: tuple[Ids, Ids, Ids, Ids], slots: int,
) -> tuple[Ids, ...]:
    raise NotImplementedError("TODO LAB-613")


def check():
    assert solve(iter(()), ((), (3,), (), ()), 2) == ()
    assert solve(iter(((3, ()),)), ((), (), (), ()), 1) == ()
    rows = ((2, (2,)), (5, (2, 3)), (7, (4,)), (8, ()), (11, ()), (19, ()))
    changes = ((8, 19), (4,), (5, 7), (2,))
    assert solve(iter(rows), changes, 1) == ((7,), (2,), (8,), (5,), (19,))
    assert solve(iter(rows), changes, 2) == ((7, 8), (2, 5), (19,))
    assert solve(iter(rows), changes, 8) == ((7, 8, 19), (2, 5))
    diamond = ((3, (1, 2)), (6, (3,)), (9, (3,)), (12, ()))
    assert solve(iter(diamond), ((3, 6, 9, 12), (), (), ()), 3) == ((12,), (6, 9), (3,))
    chain = tuple((i, (i + 1,)) for i in range(2000)) + ((2000, ()),)
    assert solve(iter(chain), (tuple(range(2001)), (), (), ()), 4) == tuple(
        (i,) for i in reversed(range(2001)))
