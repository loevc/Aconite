"""LAB-371 诊断 Agent 收到累计直方图，能直接拿某行的次数描述区间吗？

sample 来自一次只读工具调用，source 已核对。耗时非负，每个桶统计耗时
小于等于 upper 的查询总数。upper=None 表示正无穷。各行乱序且可能重复。
total、每个 cumulative、所有有限 upper 必须是非负整数，排除 bool。
每行 unit 只能为 "us"、"ms"、"s"，包括无穷桶。换算到微秒，全程使用整数。

换算后相同上界只保留一行，累计值不同则拒绝。必须有无穷桶且计数等于
total。按上界升序，无穷在最后，累计值不能下降。任一违规均抛 ValueError。

返回按上述顺序排列的 LatencyBand 元组。每个 count 只统计本区间，
第一个区间从 0 开始含两端，其后左开右闭。保留空区间和无穷桶。
没有有限桶时，无穷桶独自覆盖全部耗时。不要修改输入或按查询条数展开。

提示：类比 Java 的 TreeMap，先想好如何表示可比较的边界和重复键。
复盘：若 500 ms 的累计值是 96，为什么还不能断言第 95 百分位恰好是 500 ms？
"""

from dataclasses import replace
from itertools import permutations

from .latency_metrics import Bucket, LatencyBand, LatencySample

HOOK = "normalize_latency"


def solve(sample: LatencySample) -> tuple[LatencyBand, ...]:
    raise NotImplementedError("TODO LAB-371")


def check():
    zero = Bucket(0, "us", 1)
    short = Bucket(2, "ms", 3)
    same = Bucket(2000, "us", 3)
    slow = Bucket(1, "s", 3)
    tail = Bucket(None, "s", 7)
    sample = LatencySample("db", 7, (zero, short, same, slow, tail))
    expected = (LatencyBand(0, 1), LatencyBand(2000, 2),
                LatencyBand(1_000_000, 0), LatencyBand(None, 4))
    for order in permutations(sample.buckets):
        assert solve(replace(sample, buckets=order)) == expected
    assert solve(replace(sample, buckets=(tail, tail))) == (LatencyBand(None, 7),)
    assert solve(LatencySample("db", 0, (Bucket(None, "ms", 0),))) == (LatencyBand(None, 0),)
    big = 2**53
    huge = (Bucket(big, "us", 1), Bucket(big + 1, "us", big), Bucket(None, "us", big))
    assert solve(LatencySample("db", big, huge)) == (
        LatencyBand(big, 1), LatencyBand(big + 1, big - 1), LatencyBand(None, 0))
    invalid = [replace(sample, buckets=rows) for rows in (
        (), (short,), (tail, replace(tail, cumulative=6)), (replace(tail, unit="ns"),),
        (short, replace(same, cumulative=4), tail), (short, replace(slow, cumulative=2), tail),
        (replace(short, cumulative=8), tail), (replace(short, unit="MS"), tail))]
    invalid.append(replace(sample, total=8))
    for bad in (-1, True, 3.0):
        invalid.extend((replace(sample, buckets=(replace(short, upper=bad), tail)),
                        replace(sample, buckets=(replace(short, cumulative=bad), tail)),
                        LatencySample("db", bad, (replace(tail, cumulative=bad),))))
    for broken in invalid:
        try:
            solve(broken)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝 {broken!r}")
