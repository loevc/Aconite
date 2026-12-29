"""LAB-377 工具补查回来的累计次数，怎样并入已有直方图供后续追问？

window 是 LAB-375 检查过的单个分片窗口。bands 为 None 表示此前缺报，
total 仍然可信。replies 是本窗口多个已授权阈值的乱序回执，可重复。
每个 source 必须等于 window.source。limit_us 和 count 必须是非负整数，
排除 bool。count 表示耗时不超过 limit_us 的累计次数。

将整批回执与原有证据一起核对。相同阈值的累计次数必须完全一致，
不同阈值按升序排列时累计次数不能下降，也不能超过 total。
任一违规抛 ValueError，不得只应用一部分或修改输入。空批返回原值。

返回保留 source 和 total 的 ShardWindow。非空批次下，bands 按升序保留
所有原有和新增的有限上界，每个只出现一次，末尾保留一个无穷桶。
每个 LatencyBand.count 都是本区间的独立次数。即使次数为零也保留该桶。
重复应用同一批应得到相同的值。不要展开每次查询或逐微秒遍历。

提示：类比 Go 中合并乱序到达的统计快照。先想清楚两类 count 分别代表什么。
复盘：两份回执分别与旧桶相容，为何合在一起仍可能冲突？
"""

from dataclasses import replace
from itertools import permutations

from .latency_metrics import LatencyBand, ShardWindow, ThresholdCount

HOOK = "refine_latency_window"


def solve(window: ShardWindow, replies: tuple[ThresholdCount, ...]) -> ShardWindow:
    raise NotImplementedError("TODO LAB-377")


def check():
    w = ShardWindow("s", 10, (LatencyBand(10, 3), LatencyBand(30, 5), LatencyBand(None, 2)))
    first = ThresholdCount("s", 0, 0)
    middle = ThresholdCount("s", 15, 5)
    flat = ThresholdCount("s", 20, 5)
    tail = ThresholdCount("s", 10**15, 10)
    expected = replace(w, bands=(LatencyBand(0, 0), LatencyBand(10, 3), LatencyBand(15, 2),
                                 LatencyBand(20, 0), LatencyBand(30, 3),
                                 LatencyBand(10**15, 2), LatencyBand(None, 0)))
    for order in permutations((first, middle, flat, tail)):
        assert solve(w, (*order, middle)) == expected
        assert solve(expected, order) == expected
    missing = replace(w, bands=None)
    assert solve(missing, ()) == missing
    assert solve(missing, (tail, middle)) == replace(w, bands=(
        LatencyBand(15, 5), LatencyBand(10**15, 5), LatencyBand(None, 0)))
    assert solve(ShardWindow("s", 0), (first,)).bands == (LatencyBand(0, 0), LatencyBand(None, 0))
    invalid = [replace(flat, source="other"), replace(flat, count=4), replace(flat, count=9),
               replace(middle, count=6), ThresholdCount("s", 10, 4), replace(tail, count=11)]
    for bad in (-1, True, 1.0):
        invalid.extend((replace(first, limit_us=bad), replace(first, count=bad)))
    for bad in invalid:
        try:
            solve(w, (middle, bad))
        except ValueError:
            continue
        raise AssertionError(f"必须整批拒绝 {bad!r}")
