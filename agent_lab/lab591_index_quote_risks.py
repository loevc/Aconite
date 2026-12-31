"""LAB-591 原始报价查询器已下线，怎样用已核验的清单回答追问？

report 是一次性流，完整列出同一快照、同一费用上限下所有极小
风险区间。每项 (左端, 右端, 增量) 表示同时撤回闭区间内的报价，
最低费用增量超过上限或无解。无解记为 None。每条记录的非空
真子区间都安全。左右端各自严格递增。无需完成 LAB-590。

撤回范围扩大时，增量不会下降，无解仍无解。构建并返回函数
lookup(lo, hi)，用于同一快照和上限下的任意闭区间，0<=lo<=hi，
端点不必是报价步骤。返回 (被完整包含的记录数, 最强证据)。
最强证据是其中增量最大的一条原始三元组，无解优先于任何有限
增量，平局选左端最早的。没有完整包含的记录就返回 (0, None)。
注意区分没有证据与存在无解证据。有限增量仅是整段增量的下界。

K 条记录，构建时间与空间 O(K+1)，单次查找 O(log(K+2))，
步骤和增量可达 10**15。查询顺序任意，禁止回查报价或逐步展开。

提示　类比 Java 后端用只读索引回答多次范围查询。先用两个
有序端点序列确定候选下标范围，再想线段树的节点要保留哪条
证据。复盘　两条证据有重叠时，为什么不能把增量相加当作下界？
"""

from collections.abc import Callable, Iterable

HOOK = "index_quote_risks"
Risk = tuple[int, int, int | None]


def solve(report: Iterable[Risk]) -> Callable[[int, int], tuple[int, Risk | None]]:
    raise NotImplementedError("TODO LAB-591")


def check():
    n = 10**15
    rows = ((1, 8, 7), (3, 10, 9), (8, 11, 9), (12, 12, None), (17, n, None))
    lookup = solve(iter(rows))
    assert lookup(0, n) == (5, rows[3])
    assert lookup(2, 9) == (0, None)
    assert lookup(1, 11) == (3, rows[1])
    assert lookup(3, 10) == (1, rows[1])
    assert lookup(4, 11) == (1, rows[2])
    assert lookup(12, 12) == (1, rows[3])
    assert lookup(13, n) == (1, rows[4])
    assert lookup(2, 11) == (2, rows[1])
    assert solve(iter(()))(0, n) == (0, None)
    assert solve(iter(((1, 2, n), (2, 3, None))))(1, 3) == (2, (2, 3, None))
    assert lookup(0, n) == (5, rows[3])
