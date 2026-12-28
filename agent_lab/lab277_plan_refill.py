"""LAB-277 有限的请求次数下，如何补齐回复并减少重读？

gaps 是 276 返回的合法缺口闭区间，按序排列，合计最多 20 个缺号。序号可能相距十亿。
一次请求能读取一个闭区间，含两端最多 width 条。可跨过已收序号，但两端必须是缺号。
返回按序、互不重叠的请求区间元组，每个缺号恰好覆盖一次。允许拆开长缺口。
先最小化请求次数，再最小化读取总条数，仍相同选区间元组字典序最小的方案。
最多发 calls 次请求，无法全部覆盖返回 None。无缺口返回空元组。
width 为正整数，calls 为非负整数，均排除 bool，非法即抛 ValueError。

提示：类似 Java 批量查询，按缺号位置划分连续小组。试想首个请求的终点如何影响后缀成本。
复盘：为什么把每次请求都拉到最远的缺号，可能会多读已经拿到的消息？
"""

HOOK = "plan_refill"
Ranges = tuple[tuple[int, int], ...]


def solve(gaps: Ranges, width: int, calls: int) -> Ranges | None:
    raise NotImplementedError("TODO LAB-277")


def check():
    assert solve((), 2, 0) == ()
    assert solve(((2, 2),), 1, 0) is None
    assert solve(((2, 2), (4, 4)), 3, 2) == ((2, 4),)
    assert solve(((2, 2), (4, 4)), 2, 1) is None
    assert solve(((2, 4),), 2, 2) == ((2, 2), (3, 4))
    assert solve(((1, 1), (4, 5)), 4, 2) == ((1, 1), (4, 5))
    assert solve(((1, 1), (3, 3), (5, 5)), 3, 2) == ((1, 1), (3, 5))
    far = ((1, 1), (100_000, 100_001))
    assert solve(far, 2, 2) == far
    assert solve(((1, 20),), 4, 4) is None
    for width, calls in ((0, 2), (True, 1), (2, -1), (2, False), (1.5, 2)):
        try:
            solve((), width, calls)
        except ValueError:
            continue
        raise AssertionError("空缺口也必须检查预算")
