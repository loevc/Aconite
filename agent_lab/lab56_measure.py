"""LAB-56 · 用人工标注评估前 k 条检索结果。

返回 Scores(precision, recall, reciprocal_rank)。k 是正整数，relevant 是非空标注集。
只看前 k 个位置。同一相关 ID 只计一次，重复项仍占据位置。
precision 用命中数除以 k，不足 k 条按空位处理。recall 用命中数除以标注数。
reciprocal_rank 是首个相关结果名次的倒数，从 1 开始，无命中为零。
k 非正或标注为空时抛 ValueError。场景层负责跨查询平均。
提示　先写下每个位置是否命中，再看分母来自返回列表还是标注集。
复盘　若只有一条相关记录，为什么 Top-2 的精确率最多只有 0.5？
"""

from .retrieval import Scores

HOOK = "measure"


def solve(ranked: tuple[str, ...], relevant: frozenset[str], k: int) -> Scores:
    raise NotImplementedError("TODO LAB-56")


def check():
    gold = frozenset({"a", "b"})
    assert solve((), gold, 2) == Scores(0, 0, 0), "无返回"
    assert solve(("x", "a", "b"), gold, 2) == Scores(0.5, 0.5, 0.5), "截断后再计分"
    assert solve(("a",), gold, 4) == Scores(0.25, 0.5, 1), "缺位不补齐"
    assert solve(("a", "a", "b"), gold, 2) == Scores(0.5, 0.5, 1), "重复占位"
    assert solve(("x", "y", "b", "a"), gold, 4) == Scores(0.5, 1, 1 / 3), "首次相关名次"
    assert solve(("x", "a"), gold, 1) == Scores(0, 0, 0), "相关项在截断外"
    for labels, k in ((gold, 0), (gold, -1), (frozenset(), 1)):
        try:
            solve(("x",), labels, k)
        except ValueError:
            continue
        raise AssertionError("无有效分母")
