"""LAB-374 分片查询量相差悬殊，如何给全库计算一份可复核的延迟直方图？

expected 是可信清单，非空且无重复。每个 source 唯一标识同一时间窗里的一个
分片，各分片的查询互不重叠。rows 为乱序回调，每份 bands 均已通过 LAB-371。
先忽略清单外来源。清单内同一来源完全相同的回调只算一次，内容不一致或有
来源缺失则抛 ValueError。零查询分片也必须到齐。必须检查最后一条回调。

输出使用保守的公共分桶规则。只保留所有非空分片都显式提供的有限上界，
升序排列，最后保留无穷桶。非空指该分片查询总数大于零。即使有的桶计数
为零也保留公共边界。全库没有查询时只返回 (LatencyBand(None, 0),)。

按公共边界把每个分片的相邻区间合并，再汇总各区间的独立查询次数。
不拆分原桶，不插值，不按查询次数展开。输出 tuple 可直接交给 LAB-372。
提示：类比 Go 汇总分区统计，先检查分区清单，再考虑边界交集。
复盘：如果把缺失分片当成空分片，最慢的一组查询可能发生什么？
"""

from dataclasses import replace
from itertools import permutations

from .latency_metrics import LatencyBand, ShardHistogram

HOOK = "merge_latency_shards"


def solve(expected: tuple[str, ...], rows: tuple[ShardHistogram, ...]) -> tuple[LatencyBand, ...]:
    raise NotImplementedError("TODO LAB-374")


def check():
    a = ShardHistogram("a", (LatencyBand(5, 2), LatencyBand(10, 3), LatencyBand(20, 0),
                             LatencyBand(30, 1), LatencyBand(None, 2)))
    b = ShardHistogram("b", (LatencyBand(10, 4), LatencyBand(20, 0), LatencyBand(40, 5),
                             LatencyBand(None, 1)))
    empty = ShardHistogram("c", (LatencyBand(None, 0),))
    manifest = ("a", "b", "c")
    combined = (LatencyBand(10, 9), LatencyBand(20, 0), LatencyBand(None, 9))
    for order in permutations((a, b, empty, b)):
        assert solve(manifest, order) == combined
    assert solve(("a",), (b, a, replace(a, source="b"))) == a.bands
    assert solve(("c",), (empty,)) == empty.bands
    huge = ShardHistogram("d", (LatencyBand(11, 10**18), LatencyBand(None, 0)))
    assert solve(("d", "a"), (a, huge)) == (LatencyBand(None, 10**18 + 8),)
    changed = replace(b, bands=(LatencyBand(None, 10),))
    for broken in ((), (a, b), (a, a, empty), (a, b, empty, changed),
                   (a, b, empty, replace(a, source="c"))):
        try:
            solve(manifest, broken)
        except ValueError:
            continue
        raise AssertionError("缺失或冲突的分片不能参与全库判断")
