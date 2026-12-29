"""LAB-395 跨调用筛选偏移

left 和 right 各来自一次 LAB-394，同一双时钟且偏移稳定。
输入都已按起点升序，均为最简整数闭区间序列。返回同时满足两次调用的
最简范围，空表示无解。要求 O(m+n) 时间，除输出外使用常量空间。

提示：类比两路有序日志归并。长区间可能与对面多条记录分别相交。
"""

HOOK = "intersect_domains"


def solve(left: tuple[tuple[int, int], ...], right: tuple[tuple[int, int], ...]) -> tuple[tuple[int, int], ...]:
    raise NotImplementedError("TODO LAB-395")


def check():
    a = ((-10**12, -2), (1, 3), (6, 8))
    b = ((-2, 1), (3, 7))
    assert solve(a, b) == solve(b, a) == ((-2, -2), (1, 1), (3, 3), (6, 7))
    assert solve(a, ()) == solve((), b) == ()
    assert solve(a, a) == a
    assert solve(a, ((-1, 0), (4, 5))) == ()
