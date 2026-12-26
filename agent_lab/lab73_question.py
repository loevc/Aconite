"""LAB-73 · 一次只追问一个字段，让最难区分的分支也尽量小。

fields 是允许追问的字段，取自 service、tool，顺序代表平局优先级。
按字段值给候选分组。只能询问能分出至少两组的字段，选择最大组人数最少的
那个字段，平局取 fields 中靠前者。没有可问项时返回 None。候选互异。
提示　用 Go 的 map[string]int 统计每种回答对应的候选数。
复盘　若用户很难回答某个技术问题，只优化最大组人数是否合适？
"""

from .clarify import Option

HOOK = "question"


def solve(options: tuple[Option, ...], fields: tuple[str, ...]) -> str | None:
    raise NotImplementedError("TODO LAB-73")


def check():
    rows = (Option("a", "x"), Option("a", "y"), Option("b", "x"), Option("b", "y"))
    fields = ("service", "tool")
    assert solve(rows, fields) == "service"
    assert solve(rows[::-1], fields[::-1]) == "tool", "按字段优先级打破平局"
    assert solve(rows + (Option("a", "z"),), fields) == "tool"
    skew = rows + (Option("c", "x"), Option("d", "x"), Option("a", "z"), Option("b", "w"))
    assert solve(skew, fields[::-1]) == "service", "分组数相同但最大组不同"
    assert solve(rows[:2], ("service",)) is None
    assert solve(rows, ()) is None
    assert solve(rows[:1], fields) is None
    assert solve((), fields) is None
