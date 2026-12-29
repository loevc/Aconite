"""LAB-397 计算拥堵重叠的上下界

domain 来自 395，busy 来自 396，query 是数据库执行的非空半开时段。
给 query 两端同时加上一个可行偏移，计算与全部 busy 时段重叠的总毫秒数。
返回 (最短时长, 对应偏移, 最长时长, 对应偏移)，平局选数值最小的偏移。
没有可行偏移返回 None。上游已验证输入，不能逐毫秒遍历。

提示：画出偏移变化时的重叠曲线。除可行域端点外，哪些位置会改变斜率？
复盘：把各拥堵窗口单独求出的最大值相加，会丢掉什么约束？
"""

HOOK = "bound_congestion"


def solve(domain: tuple[tuple[int, int], ...], busy: tuple[tuple[int, int], ...],
          query: tuple[int, int]) -> tuple[int, int, int, int] | None:
    raise NotImplementedError("TODO LAB-397")


def check():
    busy = ((0, 4), (6, 8))
    q = (2, 6)
    assert solve((), busy, q) is None
    assert solve(((-3, -1), (2, 3)), busy, q) == (2, 2, 4, -2)
    assert solve(((-3, -3), (-1, -1)), busy, q) == (3, -3, 3, -3)
    assert solve(((-10**12, 10**12),), busy, q) == (0, -10**12, 4, -2)
    assert solve(((2, 4),), (), q) == (0, 2, 0, 2)
    assert solve(((0, 0),), busy, (3, 7)) == (2, 0, 2, 0)
