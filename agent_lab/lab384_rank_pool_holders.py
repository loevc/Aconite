"""LAB-384 告警触发后，哪些请求值得优先检查连接归还逻辑？

输入为同一次完整回放。traces 已按 LAB-381、382 校验，仍含完全重复的
请求和调用记录。slices 是容量为 capacity 的 LAB-382 时间线，incident
为 LAB-383 返回的其中一个事件。不要把整条时间线或整个事件跨度都算进去。

只统计事件 [start, end) 内满池且有人等待的时段，包括触发之前和之后。
每个 request_id 只计一次，按实际持有区间与这些时段的交集计算 held_ms。
在同一交集内统计查询覆盖时间 query_ms，调用编号只在单个请求内唯一。
outside_query_ms 表示交集中未被查询调用覆盖的时间。跳过没有持有交集
的请求。保留持有期间一直在查询的请求。人数变化不影响连接占用时长。

按 outside_query_ms 降序、held_ms 降序、request_id 字典序升序返回
HolderTime 元组。不能按毫秒展开。提示：类比 Go 的 trace 分析，考虑
先给拥堵时间建立前缀和索引，再计算任意半开区间里的拥堵时长。
复盘：所有 held_ms 的和应与 capacity 和 incident.busy_ms 满足什么关系？
"""

from .pool_trace import Checkout, HolderTime, PoolIncident, PoolSlice, QueryCall

HOOK = "rank_pool_holders"


def solve(traces: tuple[Checkout, ...], slices: tuple[PoolSlice, ...],
          capacity: int, incident: PoolIncident) -> tuple[HolderTime, ...]:
    raise NotImplementedError("TODO LAB-384")


def check():
    q = QueryCall("q", 5, 11)
    a = Checkout("a", 0, 0, 14, (q, q))
    b = Checkout("b", 0, 0, 8, (QueryCall("q", 4, 6),))
    c = Checkout("c", 8, 8, 14)
    rows = (c, a, b, Checkout("t", 0, None, 1), Checkout("u", 4, None, 7),
            Checkout("v", 9, None, 12), Checkout("w", 10, None, 11), b)
    slices = (PoolSlice(0, 1, 2, 1), PoolSlice(1, 4, 2, 0), PoolSlice(4, 7, 2, 1),
              PoolSlice(7, 9, 2, 0), PoolSlice(9, 10, 2, 1), PoolSlice(10, 11, 2, 2),
              PoolSlice(11, 12, 2, 1), PoolSlice(12, 14, 2, 0))
    event = PoolIncident(4, 12, 10, 6, 2, 7)
    expected = (HolderTime("c", 3, 0, 3), HolderTime("a", 6, 4, 2), HolderTime("b", 3, 2, 1))
    assert solve(rows, slices, 2, event) == expected
    assert solve(rows[::-1], slices, 2, event) == expected
    early = PoolIncident(0, 1, 1, 1, 1, 1)
    assert solve(rows, slices, 2, early) == (HolderTime("a", 1, 0, 1), HolderTime("b", 1, 0, 1))
    end = 10**15
    x = Checkout("x", 0, 0, end, (QueryCall("x", 0, end),))
    huge = (PoolSlice(0, end, 1, 1),)
    assert solve((x, Checkout("y", 0, None, end)), huge, 1, PoolIncident(0, end, 1, end, 1, end)) == (
        HolderTime("x", end, end, 0),)
