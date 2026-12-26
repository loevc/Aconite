"""LAB-55 · 合并关键词和向量两份排名。

使用倒数排名融合 RRF。每条路径从 1 开始计名次；某 ID 在该路径贡献
1 / (offset + 名次)，未出现则贡献 0。同一路径内重复 ID 只取首次出现的位置，
后续名次仍按原始位置计算。两路贡献相加，按分数降序排列，完全同分按 ID 升序。
返回最多 k 个不同 ID 组成的元组。k 和 offset 均为非负整数。
提示　用两份短列表手算一遍。若担心浮点比较，可考虑 fractions.Fraction。
复盘　某条路径只返回少量低质量结果时，等权融合会让哪些条目意外上升？
"""

HOOK = "fuse"


def solve(lexical: tuple[str, ...], dense: tuple[str, ...], k: int, offset: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-55")


def check():
    assert solve((), (), 5, 60) == (), "无候选"
    assert solve(("b",), ("a",), 2, 0) == ("a", "b"), "稳定同分"
    assert solve(("a", "b"), ("b", "a"), 2, 9) == ("a", "b"), "对称排名"
    assert solve(("z", "b"), ("x", "b"), 1, 60) == ("b",), "两路共同命中"
    assert solve((), ("x", "a"), 3, 0) == ("x", "a"), "单路可用"
    assert solve(("z", "z", "a"), ("b", "c"), 4, 0) == ("b", "z", "c", "a"), "重复不压缩名次"
    assert solve(("x", "b"), ("y", "c", "b"), 1, 0) == ("x",), "小平滑值"
    assert solve(("x", "b"), ("y", "c", "b"), 1, 60) == ("b",), "大平滑值"
    assert solve(("a",), ("a",), 0, 60) == (), "零配额"
