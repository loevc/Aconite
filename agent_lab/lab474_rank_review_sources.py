"""LAB-474 有数百个证据来源，怎样只取最值得先查的几个组合？

costs 将唯一来源名映射到非负整数费用，limit 为非负整数。
返回惰性迭代器，依次产出 (总费用, 按名称升序排列的来源元组)。
沿用 LAB-473 的顺序，依次按总费用、来源数量、名称元组升序比较。
空集也要参与排序。每个子集只出现一次，最多产出 limit 个，
若组合不足则自然结束。不得修改 costs，不调用复核服务。

调用方可能提前停止。禁止枚举全部子集后排序，也不要预先生成
limit 个结果。允许预排序来源。产出前 k 项时，除来源表外最多保留
O(k+1) 个候选组合，不能每弹出一项就加入所有可能的单项扩展。

提示　类比 Java 的 PriorityQueue。把单个来源按费用和名称排序，
尝试给每个非空组合找一个唯一前驱。关注组合中排序位置最靠后的
来源，考虑它和前一个来源是否同时出现。检查免费来源和同价来源
是否会破坏前驱优先的性质。无需完成 LAB-473。
复盘　若前十个组合都无法支持目标，能否据此宣告无解？
"""

from collections.abc import Iterator
from itertools import islice

HOOK = "rank_review_sources"


def solve(costs: dict[str, int], limit: int) -> Iterator[tuple[int, tuple[str, ...]]]:
    raise NotImplementedError("TODO LAB-474")


def check():
    assert tuple(solve({}, 0)) == ()
    assert tuple(solve({}, 10)) == ((0, ()),)
    costs = {"z": 0, "c": 2, "b": 1, "a": 1}
    original = costs.copy()
    expected = (
        (0, ()), (0, ("z",)), (1, ("a",)), (1, ("b",)),
        (1, ("a", "z")), (1, ("b", "z")), (2, ("c",)), (2, ("a", "b")),
        (2, ("c", "z")), (2, ("a", "b", "z")), (3, ("a", "c")), (3, ("b", "c")),
        (3, ("a", "c", "z")), (3, ("b", "c", "z")), (4, ("a", "b", "c")),
        (4, ("a", "b", "c", "z")),
    )
    for limit in (0, 1, 5, 9, 16, 20):
        assert tuple(solve(costs, limit)) == expected[:limit]
    assert costs == original
    many = {f"s{i:03}": 0 for i in reversed(range(500))}
    stream = solve(many, 10**9)
    assert iter(stream) is stream
    assert next(stream) == (0, ())
    assert tuple(islice(stream, 500, 503)) == (
        (0, ("s000", "s001")), (0, ("s000", "s002")), (0, ("s000", "s003")))
