"""LAB-162 · 证据更正后还有哪些补查路径？

paths 是可替代的充分证据组合，每组内部的证据必须全部成立。known 是
已核验的事实，excluded 是本次已无法取得的事实，两者互斥。对每条仍
可能满足的路径，找出尚缺的证据。去重并剔除其他缺项组合的严格超集。
按数量升序，同数量按组内 ID 排序后的字典序，返回 frozenset 元组。
已满足任一路径时只返回 (frozenset(),)，没有可行路径则返回 ()。
提示　类比 Java 的 Set 运算，原本互不包含的路径扣除已知项后可能有包含关系。
复盘　“查不到这条证据”和“已经证明它是假的”能否写成相同的报告？
"""

HOOK = "residual_needs"
Facts = frozenset[str]


def solve(paths: tuple[Facts, ...], known: Facts, excluded: Facts) -> tuple[Facts, ...]:
    raise NotImplementedError("TODO LAB-162")


def check():
    empty, x, a, b = map(frozenset, ("", "x", "a", "b"))
    paths = tuple(map(frozenset, ("abc", "xb", "xa", "a", "cd", "cd")))
    assert solve(paths, x, empty) == (a, b, frozenset("cd"))
    assert solve(paths[::-1], x, a) == (b, frozenset("cd"))
    assert solve(paths, a, b) == (empty,)
    assert solve(paths, empty, frozenset("abd")) == ()
    assert solve((), x, empty) == ()
    assert solve((empty,), empty, empty) == (empty,)
    assert solve((x, a, x | a), empty, empty) == (a, x)
