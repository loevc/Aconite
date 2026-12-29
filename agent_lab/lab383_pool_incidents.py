"""LAB-383 连接池短暂恢复后又满了，应该合成一次告警吗？

slices 是 LAB-382 已核验的连续时间线，可为空。capacity 和 threshold_ms
为正整数，grace_ms 为非负整数，均排除 bool。参数非法抛 ValueError。
只有 held 等于 capacity 且 waiting 大于零的时段算拥堵。

把相邻拥堵段之间的整个非拥堵间隔与 grace_ms 比较。小于等于时合并，
否则另起事件。先合并再筛选。仅返回实际拥堵时间累计达到 threshold_ms
的事件，按时间升序组成 tuple。事件从第一段拥堵的起点到最后一段拥堵
的终点，窗口结束时直接结算，不延长尾部。每个事件返回一个 PoolIncident。

triggered_at 为累计实际拥堵时间首次达到阈值的绝对时刻，可以等于某段终点。
busy_ms 为所有拥堵段的总时长。peak_waiting 为这些段里的最大等待人数。
waiter_ms 为这些段中每段等待人数乘以时长的总和。统计包括触发前后，
合并进去的非拥堵间隔不参与上述四项。多人同时等待不会加快触发。

要求一次线性扫描，不逐毫秒展开。提示：类比 Go 的定时告警，分别记录
事件开始、上次拥堵结束和累计时长。复盘：如果把每个空档切成多段，
逐段比较宽限值会不会把两次独立的故障误合并？
"""

from .pool_trace import PoolIncident, PoolSlice

HOOK = "pool_incidents"


def solve(slices: tuple[PoolSlice, ...], capacity: int, threshold_ms: int,
          grace_ms: int) -> tuple[PoolIncident, ...]:
    raise NotImplementedError("TODO LAB-383")


def check():
    rows = (PoolSlice(10, 12, 2, 2), PoolSlice(12, 13, 1, 8), PoolSlice(13, 14, 2, 0),
            PoolSlice(14, 17, 2, 1), PoolSlice(17, 18, 2, 3), PoolSlice(18, 21, 0, 0),
            PoolSlice(21, 25, 2, 1), PoolSlice(25, 26, 1, 9))
    assert solve(rows, 2, 4, 1) == (PoolIncident(14, 18, 18, 4, 3, 6),
                                    PoolIncident(21, 25, 25, 4, 1, 4))
    assert solve(rows, 2, 4, 2) == (PoolIncident(10, 18, 16, 6, 3, 10),
                                    PoolIncident(21, 25, 25, 4, 1, 4))
    assert solve(rows, 2, 2, 3) == (PoolIncident(10, 25, 12, 10, 3, 14),)
    assert solve(rows, 2, 11, 99) == ()
    assert solve(rows[:1], 2, 2, 0) == (PoolIncident(10, 12, 12, 2, 2, 4),)
    assert solve(rows[1:3], 2, 1, 0) == ()
    assert solve((), 1, 1, 0) == ()
    huge = 10**15
    assert solve((PoolSlice(0, huge, 1, 3),), 1, 7, 0) == (PoolIncident(0, huge, 7, huge, 3, 3 * huge),)
    for args in ((0, 1, 0), (1, 0, 0), (1, 1, -1), (True, 1, 0), (1, True, 0),
                 (1, 1, False), (1, 1.0, 0), (1, 1, 0.5)):
        try:
            solve((), *args)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝非法告警参数 {args!r}")
