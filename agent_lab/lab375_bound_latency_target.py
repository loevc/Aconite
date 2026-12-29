"""LAB-375 慢分片的直方图没有返回，还能确认全库 P95 达标吗？

windows 是同一窗口下互不重叠的分片清单，来源唯一，顺序可信。
每项 total 由独立计数器给出。bands 为 None 表示缺报，否则为 LAB-371
验证过的直方图。各 total 和 limit_us 必须是非负整数，basis_points 是
1 至 10000 的整数，均排除 bool。收到的直方图总数须等于该分片 total。
任一违规抛 ValueError，即使前面分片已足以决定结果。

返回 TargetBounds。minimum 和 maximum 是全库耗时不超过 limit_us 的
查询次数可达到的最小、最大值。每次查询可独立取所属区间内任意非负耗时，
缺报的查询可取任意非负耗时。按原序在 uncertain 中列出计数仍有多种
可能的来源，即使全库结论已经确定也要保留。注意零计数的跨界桶。

全库总量 N 包含缺报分片。N 为零时 verdict="no_data"，rank=None。
否则按最近秩法取从 1 开始的 ceil(N × basis_points / 10000)。目标是该名次
的耗时不超过阈值。必定满足返回 "met"，必定超标返回 "breach"，其余
返回 "unknown"。不补查、不插值、不展开查询明细，全程用整数运算。

提示：类比 Go 服务汇总分片响应，分别考虑最乐观和最保守的完成情况。
复盘：某个分片的分桶比其他分片更细时，先合并公共边界会损失什么？
"""

from dataclasses import replace

from .latency_metrics import LatencyBand, ShardWindow, TargetBounds

HOOK = "bound_latency_target"


def solve(windows: tuple[ShardWindow, ...], basis_points: int, limit_us: int) -> TargetBounds:
    raise NotImplementedError("TODO LAB-375")


def check():
    a = ShardWindow("z", 8, (LatencyBand(10, 5), LatencyBand(20, 2), LatencyBand(None, 1)))
    b = ShardWindow("a", 2)
    empty = ShardWindow("e", 0)
    rows = (a, empty, b)
    assert solve(rows, 5000, 10) == TargetBounds("met", 5, 5, 7, ("a",))
    assert solve(rows, 7000, 10) == TargetBounds("unknown", 7, 5, 7, ("a",))
    assert solve(rows, 7001, 10) == TargetBounds("breach", 8, 5, 7, ("a",))
    assert solve(rows, 9500, 15) == TargetBounds("breach", 10, 5, 9, ("z", "a"))
    assert solve(rows, 9500, 21) == TargetBounds("unknown", 10, 7, 10, ("z", "a"))
    assert solve(rows, 1, 0) == TargetBounds("unknown", 1, 0, 7, ("z", "a"))
    exact = ShardWindow("x", 2, (LatencyBand(0, 2), LatencyBand(10, 0), LatencyBand(None, 0)))
    assert solve((exact,), 10000, 5) == TargetBounds("met", 2, 2, 2)
    assert solve((empty,), 9500, 10) == solve((), 1, 0) == TargetBounds("no_data", None, 0, 0)
    huge = 10**18
    assert solve((ShardWindow("h", 2 * huge + 1),), 5000, 1) == TargetBounds(
        "unknown", huge + 1, 0, 2 * huge + 1, ("h",))
    invalid = [((exact, replace(a, total=7)), 1, 10), ((), 10001, 10), ((), 0, 10)]
    for bad in (True, -1, 1.0):
        invalid.extend([((replace(empty, total=bad),), 1, 0), ((), bad, 0), ((), 1, bad)])
    for args in invalid:
        try:
            solve(*args)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝非法清单或参数 {args!r}")
