"""LAB-206 已知可行增速，最早和最晚什么时候写满？

bands 与 205 相同，所有用量均不超过 capacity。rates 给出非空可行整数增速区间。
假设容量不变，任一可行轨迹在末次采样后延续原增速。以末次采样为第 0 分钟，
第一次达到或超过容量的整数分钟即为写满时间。已满记 0，未满且不增长视为永不写满。
返回 Horizon，earliest 是所有有限时间的最小值，没有则为 None。
latest 是最晚时间，只要存在永不写满的可能就为 None。
必须保证末次用量与增速来自同一条可行轨迹。不能枚举分钟、用量或增速。

提示：把各历史区间按给定增速平移到末次采样。想想增速变大时，
这些区间交集的两端会如何移动。类比 Go 的整数超时换算，留意向上取整。
复盘：为什么这里的范围不能解释为统计置信区间？
"""

from .disk_horizon import Band, Horizon

HOOK = "full_horizon"


def solve(capacity: int, bands: tuple[Band, ...], rates: tuple[int, int]) -> Horizon:
    raise NotImplementedError("TODO LAB-206")


def check():
    steady = (Band(10, 395, 404), Band(11, 405, 414), Band(12, 415, 424))
    assert solve(1000, steady, (6, 14)) == Horizon(42, 98)
    constrained = (Band(0, 0, 0), Band(1, 1, 1), Band(2, 0, 10))
    assert solve(10, constrained, (1, 1)) == Horizon(8, 8)
    assert solve(10**20, constrained, (1, 1)) == Horizon(10**20 - 2, 10**20 - 2)
    assert solve(100, tuple(Band(i, 42, 42) for i in range(3)), (0, 0)) == Horizon(None, None)
    assert solve(100, tuple(Band(i, 100, 100) for i in range(3)), (0, 0)) == Horizon(0, 0)
    assert solve(1000, tuple(Band(i, 415, 424) for i in range(3)), (0, 4)) == Horizon(144, None)
    assert solve(1000, tuple(Band(i, 995, 1000) for i in range(3)), (0, 2)) == Horizon(0, None)
