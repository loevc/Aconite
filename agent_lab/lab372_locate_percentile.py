"""LAB-372 模型说 P95 恰好是 500 毫秒，直方图能证明到哪一步？

bands 是 LAB-371 已核验的有序非空区间元组，count 为各区间独立计数，
最后一个上界为 None。耗时非负。basis_points 以万分之一为单位，
9500 表示 P95，9990 表示 P99.9。必须是 1 到 10000 的整数，排除 bool，
非法抛 ValueError。先校验参数，即使总查询量为零。

采用最近秩法。把 N 次查询按耗时从小到大排列，取第 ceil(N × p) 个，
p = basis_points / 10000，名次从 1 开始。N 为零返回 None。其余情况
返回 PercentileRange(rank, above_us, through_us)，保留该名次所在桶的边界。
above_us 为不含的下界，None 表示从 0 开始且包含 0。through_us 为包含的
上界，None 表示没有有限上界。空桶仍然划分区间。不要在桶内插值。

只用整数运算，时间随桶数线性增长，额外空间为常数，不展开原始样本。
提示：类比 Go 中按页定位第 k 条记录，考虑 k 刚好等于某页末尾序号。
复盘：没有查询发生与全部查询耗时为零，给用户的答复应有何区别？
"""

from .latency_metrics import LatencyBand, PercentileRange

HOOK = "locate_percentile"


def solve(bands: tuple[LatencyBand, ...], basis_points: int) -> PercentileRange | None:
    raise NotImplementedError("TODO LAB-372")


def check():
    empty = (LatencyBand(None, 0),)
    assert solve(empty, 9500) is None
    assert solve((LatencyBand(None, 1),), 1) == PercentileRange(1, None, None)
    bands = (LatencyBand(0, 1), LatencyBand(10, 0), LatencyBand(20, 18),
             LatencyBand(40, 0), LatencyBand(None, 1))
    for bp, expected in (
        (1, PercentileRange(1, None, 0)),
        (500, PercentileRange(1, None, 0)),
        (501, PercentileRange(2, 10, 20)),
        (9500, PercentileRange(19, 10, 20)),
        (9501, PercentileRange(20, 40, None)),
        (10000, PercentileRange(20, 40, None)),
    ):
        assert solve(bands, bp) == expected, bp
    assert solve((LatencyBand(15, 3), LatencyBand(None, 0)), 10000) == PercentileRange(3, None, 15)
    huge = 10**18
    sparse = (LatencyBand(3, huge), LatencyBand(None, huge + 1))
    assert solve(sparse, 5000) == PercentileRange(huge + 1, 3, None)
    for invalid in (0, -1, True, 9500.0, 10001, "95"):
        try:
            solve(empty, invalid)
        except ValueError:
            continue
        raise AssertionError(f"必须先拒绝非法分位参数 {invalid!r}")
