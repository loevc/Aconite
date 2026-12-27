"""LAB-205 哪些恒定增速与全部观测相容？

bands 至少三项，时间严格递增。各项给出实际用量的整数闭区间，单位为 MiB。
设第一次采样时用量为未知非负整数，此后每分钟增加相同的非负整数 MiB。
要有同一个起始用量和同一个增速能同时满足全部读数。返回最小、最大可行增速，
无解返回 None。时间、容量可能很大，不允许枚举每分钟、每种用量或增速。

提示：把每个观测区间平移回第一个时刻。要让所有区间有公共交集，
任一左端点和其他右端点应满足什么关系？留意除法时的取整方向。
复盘：只检查每对相邻记录是否各自允许某个速度，会漏掉什么约束？
"""

from .disk_horizon import Band

HOOK = "growth_rates"


def solve(bands: tuple[Band, ...]) -> tuple[int, int] | None:
    raise NotImplementedError("TODO LAB-205")


def check():
    assert solve((Band(10, 395, 404), Band(11, 405, 414), Band(12, 415, 424))) == (6, 14)
    assert solve((Band(0, 0, 0), Band(1, 0, 10), Band(2, 5, 5))) is None
    assert solve((Band(1, 2, 2), Band(3, 6, 6), Band(6, 12, 12))) == (2, 2)
    assert solve((Band(1, 5, 5), Band(2, 4, 4), Band(3, 3, 3))) is None
    assert solve((Band(0, 0, 10), Band(1, 1, 3), Band(2, 10, 15))) is None
    assert solve(tuple(Band(i, 1, 10) for i in range(3))) == (0, 4)
    n = 10**18
    assert solve((Band(0, 0, 0), Band(n, 0, n), Band(2*n, 1, 2*n))) == (1, 1)
