"""LAB-396 重建连接池拥堵窗口

每行代表一个独立请求等待连接的半开时段 [start,end)，已按请求去重，
时间相同的两行仍代表两个请求。输入无序。输出同时等待数至少为 k 的
所有极大半开时段，按起点升序。首尾相接要合并，零时长忽略。
k 非正或任一起点晚于终点抛 ValueError。要求 O(n log n)。

提示：Java 服务中归还与借出可能在同一毫秒发生。考虑同刻所有变化。
"""

HOOK = "find_congestion"


def solve(waits: tuple[tuple[int, int], ...], k: int) -> tuple[tuple[int, int], ...]:
    raise NotImplementedError("TODO LAB-396")


def check():
    a = ((3, 5), (1, 3), (0, 7), (5, 5))
    assert solve(a, 2) == ((1, 5),)
    assert solve(a, 3) == solve((), 1) == ()
    assert solve(((1, 3), (3, 5)), 2) == ()
    assert solve(((0, 10**12),) * 2, 2) == ((0, 10**12),)
    for rows, k in (((), 0), (((9, 1),), 2)):
        try:
            solve(rows, k)
        except ValueError:
            continue
        raise AssertionError("阈值与时间方向都要检查")
