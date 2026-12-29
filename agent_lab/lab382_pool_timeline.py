"""LAB-382 多个请求同时排队，连接池真正满载且有人等待了多久？

traces 是同一固定容量池的完整回放。各 Checkout 已由 LAB-381 校验，时钟
一致，乱序到达。相同 request_id 的完全相同轨迹只计一次，内容不同抛
ValueError，即使在窗口外。capacity 为正整数，start、end 为非负整数且
start < end，均排除 bool，违规抛 ValueError。

返回按时间升序的 PoolSlice 元组，恰好覆盖 [start, end)，包括无人活动的
时段。每段记录同时持有连接的请求数 held 和等待取得连接的请求数 waiting。
等待从 requested 到 acquired，超时则到 finished。持有从 acquired 到
finished，超时没有持有区间。所有区间左闭右开，零时长不贡献人数。

跨窗口的请求只计交集。同一时刻的所有事件一起生效。相邻且两个计数都
相同的段必须合并，不能出现零长度段。窗口内任意正长度段的 held 超过
capacity 则抛 ValueError。等待时不要求满池。不可按毫秒遍历或展开。

提示：类比 Java 的 TreeMap 时间事件表，先考虑窗口起点已有连接的情形。
复盘：面积相同的两条等待人数曲线，峰值和持续时间是否一定相同？
"""

from dataclasses import replace
from itertools import permutations

from .pool_trace import Checkout, PoolSlice

HOOK = "pool_timeline"


def solve(traces: tuple[Checkout, ...], capacity: int, start: int, end: int) -> tuple[PoolSlice, ...]:
    raise NotImplementedError("TODO LAB-382")


def check():
    a = Checkout("a", 0, 1, 5)
    b = Checkout("b", 3, 5, 9)
    c = Checkout("c", 4, None, 7)
    expected = (PoolSlice(2, 3, 1, 0), PoolSlice(3, 4, 1, 1), PoolSlice(4, 5, 1, 2),
                PoolSlice(5, 7, 1, 1), PoolSlice(7, 8, 1, 0))
    for order in permutations((a, b, c, b)):
        assert solve(order, 1, 2, 8) == expected
    swap = Checkout("d", 5, 5, 9)
    zero = Checkout("z", 4, 4, 4)
    assert solve((swap, a, zero), 1, 1, 9) == (PoolSlice(1, 9, 1, 0),)
    assert solve((a, swap), 1, 0, 10) == (
        PoolSlice(0, 1, 0, 1), PoolSlice(1, 9, 1, 0), PoolSlice(9, 10, 0, 0))
    assert solve((b, c), 1, 4, 5) == (PoolSlice(4, 5, 0, 2),)
    assert solve((), 2, 0, 10**15) == (PoolSlice(0, 10**15, 0, 0),)
    other = replace(a, request_id="other")
    assert solve((a, other, swap), 1, 5, 9) == (PoolSlice(5, 9, 1, 0),)
    invalid = [((a, other), 1, 4, 6), ((a, replace(a, finished=4)), 2, 6, 9)]
    for args in ((0, 0, 1), (True, 0, 1), (1, -1, 2), (1, False, 2),
                 (1, 0, 1.0), (1, 2, 2), (1, 3, 2)):
        invalid.append(((), *args))
    for args in invalid:
        try:
            solve(*args)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝轨迹冲突、容量矛盾或非法参数 {args!r}")
