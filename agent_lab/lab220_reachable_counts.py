"""LAB-220 哪些写满数量真的可达？

每轮必须选一个方案，轮内 code 唯一，只有显式提供 skip 才能跳过。
仅通过确定性的 apply(当前状态, 方案) 获取下一状态，None 表示该分支不可行。
同一轮、同一 Space、同一方案最多调用一次。全部轮次结束后统计 free 为零的卷数。
返回每个可达数量对应的字典序最小 code 元组。没有轮次时保留初始状态和空路径。
任一轮无可行选择时返回空字典。输入只读。

提示：把 Space 当作 Go map 的键。两个状态都写满一个卷，下一轮能做的事一定相同吗？
复盘：为什么只保留最小和最大数量会丢信息？
"""

from collections.abc import Callable

from .write_quota import Choice, Paths, Space, Waves

HOOK = "reachable_counts"


def solve(start: Space, waves: Waves, apply: Callable[[Space, Choice], Space | None]) -> Paths:
    raise NotImplementedError("TODO LAB-220")


def check():
    start, left, right = Space((1, 1), 2), Space((0, 1), 1), Space((1, 0), 1)
    seen = set()
    edges = {
        (start, "z"): left, (start, "a"): left, (start, "b"): right,
        (left, "end"): Space((0, 0), 0), (right, "end"): right,
    }

    def apply(state, choice):
        key = state, choice.code
        assert key not in seen, "同一轮重复展开了相同状态"
        seen.add(key)
        return edges.get(key)

    assert solve(left, (), apply) == {1: ()}
    assert solve(start, ((),), apply) == {}
    assert solve(start, ((Choice("blocked", ()),),), apply) == {}
    first = tuple(Choice(code, ()) for code in ("z", "b", "a"))
    assert solve(start, (first, (Choice("end", ()),)), apply) == {1: ("b", "end"), 2: ("a", "end")}
    seen.clear()
    assert solve(start, (first,), apply) == {1: ("a",)}
