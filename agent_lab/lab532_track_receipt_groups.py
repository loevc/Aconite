"""LAB-532 新证据到达后，为什么已计入的支持票反而会减少？

rows 是同一复查问题的一次性响应流。每项 (支持假设, 实际来源)
由布尔值和非空节点名集合组成。来源也可能为 None，表示未通过
核验，忽略这条响应但仍输出当前统计。无需完成 LAB-531。

本题采用保守计票规则。来源有交集的响应归为一组，关联可以传递。
组内全部支持或全部反对时只计一票，两种意见都有则整组记为冲突，
不给任何一方计票。不同组只表示未发现共享来源，不能证明统计独立。

返回迭代器。每读一条立即产出 (支持组数, 反对组数, 冲突组数)，
不可预读下一条。旧统计可能因新响应连接多个组而改变。
提示　类比 Java 并查集，在根上记录组内见过的意见。合并前要撤销
哪些贡献？同一组的多个节点同时出现时要注意什么？
复盘　只保存三项计数，进程重启后能正确继续合并吗？
要求只保留与不同节点数成正比的状态，避免每轮扫描历史。
"""

from collections.abc import Iterable, Iterator

HOOK = "track_receipt_groups"
Row = tuple[bool, frozenset[str] | None]
Counts = tuple[int, int, int]


def solve(rows: Iterable[Row]) -> Iterator[Counts]:
    raise NotImplementedError("TODO LAB-532")


def check():
    assert list(solve(iter(()))) == []
    fs = frozenset
    rows = iter(((False, None), (True, fs("ab")), (True, fs("c")), (False, fs("d")),
                 (True, fs("abc")), (False, fs("bd")), (True, fs("ad")), (False, None)))
    assert list(solve(rows)) == [
        (0, 0, 0), (1, 0, 0), (2, 0, 0), (2, 1, 0),
        (1, 1, 0), (0, 0, 1), (0, 0, 1), (0, 0, 1),
    ]
    rows = ((True, fs("a")), (False, fs("a")), (False, fs("b")), (True, fs("b")), (True, fs("ab")))
    assert list(solve(iter(rows)))[-2:] == [(0, 0, 2), (0, 0, 1)]

    def source():
        yield False, fs({"node"})
        raise AssertionError("不得预读下一条响应")

    assert next(solve(source())) == (0, 1, 0)
    many = ((True, fs({str(i)})) for i in range(20000))
    for i, counts in zip(range(1, 20001), solve(many), strict=True):
        assert counts == (i, 0, 0)
