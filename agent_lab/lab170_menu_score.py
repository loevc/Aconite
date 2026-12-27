"""LAB-170 · 衡量工具目录在一次故障后的能力。

offers 把工具名映射为可提供的能力集合。每个 Goal 有非空的需求集合和
正整数权重。只要所有可用工具的能力并集覆盖该目标的全部需求，就加上
它的权重一次。不同目标独立计分，多种工具能完成同一个目标也不重复加分。
返回 Score，normal 是全部可用时的总分，worst 是任意一个工具失效后的
最低总分。空目录两项都为零。不要修改输入。
提示　类比 Go 服务降级演练，按工具移除能力时注意其他工具的重叠部分。
复盘　联合工具失效时，哪些依赖可能同时丢失？
"""

from .tool_menu import Goal, Score

HOOK = "menu_score"


def solve(offers: dict[str, frozenset[str]], goals: tuple[Goal, ...]) -> Score:
    raise NotImplementedError("TODO LAB-170")


def check():
    a, b, ab = map(frozenset, ("a", "b", "ab"))
    goals = (Goal(a, 2), Goal(b, 5), Goal(ab, 9))
    pair = {"left": a, "right": b}
    assert solve({}, goals) == Score(0, 0)
    assert solve(pair, ()) == Score(0, 0)
    assert solve({"all": ab}, goals) == Score(16, 0)
    assert solve(pair, goals) == Score(16, 2)
    assert solve({**pair, "second": b}, goals) == Score(16, 5)
    assert solve({**pair, "all": ab}, goals) == Score(16, 16)
    assert solve({"a": a, "copy": a}, goals) == Score(2, 2)
    assert pair == {"left": a, "right": b}
