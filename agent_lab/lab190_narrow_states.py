"""LAB-190 用同一请求的旁路记录缩小在线集合。

before 按请求 ID 保存可能状态，每个请求至少有一种。tools 是合法工具全集。
每条 Fact 只约束对应请求中指定工具是否在线。一次合并整页，返回新字典，
保留全部请求及各自相容状态的原顺序。重复事实无额外影响。不得修改输入。
未知请求、未知工具、矛盾记录或任一请求无剩余状态时，整页返回 None。

提示：类比 Java 中批量更新的事务边界，先确定哪些记录属于同一个业务键。
复盘：两份日志都只有 direct 成功，为什么不能把 r1 的观测套给 r2？
"""

from .archive_review import Fact, Possibilities

HOOK = "narrow_states"


def solve(before: Possibilities, tools: frozenset[str], facts: tuple[Fact, ...]) -> Possibilities | None:
    raise NotImplementedError("TODO LAB-190")


def check():
    a, ab, empty = frozenset("a"), frozenset("ab"), frozenset()
    before = {"1": (ab, empty, a), "2": (ab, empty, a)}
    original = before.copy()
    yes, no = Fact("1", "a", True), Fact("2", "a", False)
    result = solve(before, ab, (yes, no, yes))
    assert result == {"1": (ab, a), "2": (empty,)}
    assert solve(result, ab, (Fact("1", "b", False),)) == {"1": (a,), "2": (empty,)}
    assert solve(result, ab, (Fact("2", "a", True),)) is None
    assert solve(before, ab, (yes, Fact("1", "a", False))) is None
    assert solve(before, ab, (Fact("1", "x", False),)) is None
    assert solve(before, ab, (Fact("3", "a", True),)) is None
    copy = solve(before, ab, ())
    assert copy == original and copy is not before and before == original
