"""LAB-394 保留互斥的匹配候选

数据库日志缺少唯一行号。一次调用有多个候选执行，恰有一个是真的。
每个候选给出一个可行的整数毫秒闭区间。返回所有可能取值的有序、
互不相邻的最简闭区间元组。逆序端点抛 ValueError，无候选返回空。
允许重复、嵌套与负值。要求 O(n log n)，不能展开区间。

提示：类比 SQL 的 OR 条件。为什么不能直接拿最小值和最大值？
"""

HOOK = "merge_candidates"


def solve(rows: tuple[tuple[int, int], ...]) -> tuple[tuple[int, int], ...]:
    raise NotImplementedError("TODO LAB-394")


def check():
    assert solve(()) == ()
    assert solve(((1, 1), (-2, -1), (-4, -2), (1, 1))) == ((-4, -1), (1, 1))
    assert solve(((0, 10**15), (2, 3), (-1, -1))) == ((-1, 10**15),)
    assert solve(((0, 0), (2, 2), (1, 1))) == ((0, 2),)
    try:
        solve(((0, 8), (6, 4)))
    except ValueError:
        return
    raise AssertionError("嵌套的非法候选也要拒绝")
