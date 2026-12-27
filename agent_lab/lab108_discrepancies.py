"""LAB-108 · 对照单独查询，定位合并优化改变的第一条日志。

expected 和 actual 均为请求键到有序日志编号元组的映射。按请求键字典序，
每个不一致的请求只返回一条 Difference。若任意一方缺少整个键，后三项均为 None，
即使另一方是空元组也要报告。双方都有键时，报告第一个差异的零基位置和左右编号。
较短的一侧在缺失位置填 None。完全相同的键不报告。返回元组，不修改输入。
提示　类比 Java 中的逐项回归断言。普通 zip 在短序列结束时会发生什么？
复盘　若对照查询和共享查询读取不同的数据库快照，差异是否一定来自合并优化？
"""

from .grouped import Difference

HOOK = "discrepancies"


def solve(expected: dict[str, tuple[int, ...]],
          actual: dict[str, tuple[int, ...]]) -> tuple[Difference, ...]:
    raise NotImplementedError("TODO LAB-108")


def check():
    left = {"z": (8, 7), "a": (), "b": (3, 2), "same": (1,), "c": (5,)}
    right = {"b": (2, 3), "z": (8,), "same": (1,), "extra": (), "c": (5, 4)}
    before = left.copy(), right.copy()
    assert solve(left, right) == (
        Difference("a", None, None, None), Difference("b", 0, 3, 2),
        Difference("c", 1, None, 4), Difference("extra", None, None, None),
        Difference("z", 1, 7, None),
    ), "缺键、乱序与尾部缺失"
    assert (left, right) == before
    assert solve(left, left.copy()) == ()
    assert solve({}, {}) == ()
    assert solve({"k": (4, 3, 2)}, {"k": (4, 4, 1)}) == (Difference("k", 1, 3, 4),)
