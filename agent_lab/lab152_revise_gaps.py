"""LAB-152 · 在读取档案之前扣除迟到的数据包。

spans 是一次调用已知的缺口，按起点升序排列的非负整数左闭右开区间，
非空、互不重叠且不相邻。arrivals 是同一次调用随后收到的有效数据包序号，
可能乱序、重复，也可能已在缺口之外。只移除确实缺失且现在已收到的位置。
返回剩余缺口的极大连续区间元组，按起点升序，全部补齐返回 ()。
不要展开整个序号空间。提示　类比 Go 中消费分区消息时更新待补读区间。
复盘　为什么不能简单地从总预算需求里减掉收到的消息条数？
"""

HOOK = "revise_gaps"
Spans = tuple[tuple[int, int], ...]


def solve(spans: Spans, arrivals: tuple[int, ...]) -> Spans:
    raise NotImplementedError("TODO LAB-152")


def check():
    gaps = ((0, 3), (5, 9), (12, 13))
    assert solve((), (0,)) == ()
    assert solve(gaps, ()) == gaps
    assert solve(gaps, (9, 3, 4, 11, 13)) == gaps
    assert solve(gaps, (12, 6, 1, 6, 8, 4)) == ((0, 1), (2, 3), (5, 6), (7, 8))
    assert solve(((1, 4),), (3, 1, 2, 1)) == ()
    assert solve(((0, 100_000),), (0, 1, 9, 99_999)) == ((2, 9), (10, 99_999))
