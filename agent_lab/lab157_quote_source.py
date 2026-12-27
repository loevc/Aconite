"""LAB-157 · 选择足以覆盖整句引用的授权来源。

refs 为 LAB-156 返回的包号。spans 是 LAB-155 返回的互不重叠的左闭右开
区间，标签为 live、archive 或 both，both 表示两种渠道都持有同一包。
allowed 是本工单允许使用的渠道集合，可能为空。只核对被引用的包。
如果一个获准渠道能单独覆盖全部引用，返回该渠道，两者都能时优先 live。
只有两者合用才覆盖时返回 mixed。空引用、来源缺失或授权不足返回 None。
提示　类比 Java Set 的交集与并集。先想清楚“每包至少有一个来源”和
“存在一个来源覆盖每包”有什么区别。
复盘　若一份档案和实时流来自同一次调用，它们能证明发生了两次告警吗？
"""

HOOK = "quote_source"
Spans = tuple[tuple[int, int, str], ...]


def solve(refs: tuple[int, ...], spans: Spans, allowed: frozenset[str]) -> str | None:
    raise NotImplementedError("TODO LAB-157")


def check():
    spans = ((0, 2, "both"), (2, 4, "live"), (5, 7, "archive"))
    all_sources = frozenset({"live", "archive"})
    assert solve((0, 1), spans, all_sources) == "live"
    assert solve((0, 1), spans, frozenset({"archive"})) == "archive"
    assert solve((1, 3), spans, all_sources) == "live"
    assert solve((0, 5), spans, all_sources) == "archive"
    assert solve((1, 2, 6), spans, all_sources) == "mixed"
    assert solve((2, 5), spans, frozenset({"archive"})) is None
    assert solve((1, 4), spans, all_sources) is None
    assert solve((0,), spans, frozenset()) is None
    assert solve((), spans, all_sources) is None
