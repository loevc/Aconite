"""LAB-17 · 分析角色如何检验一个假设？

expected 是本轮假设所需的非空观察元组，各工具唯一。packet 每种工具最多一条。
只考虑假设涉及的工具。任一已观察值不同则返回 Assessment("conflict", 冲突引用, ())。
若无冲突但缺少观察，返回 Assessment("incomplete", 已匹配引用, 缺失工具名)。
全部匹配则返回 Assessment("supported", 全部匹配引用, ())。引用和缺失项均按
expected 的顺序排列。精确比较原值，不把缺失项当成反证。
提示　对照 SQL 的三值逻辑，未知和假分别会让你采取什么后续动作？
复盘　为什么 supported 仍然只是对这条假设的支持，不能断言唯一根因？
"""

from .runtime import Event
from .team import Assessment, Evidence

HOOK = "assess"


def solve(expected: tuple[Event, ...], packet: tuple[Evidence, ...]) -> Assessment:
    raise NotImplementedError("TODO LAB-17")


def check():
    a, b, c = Event("a", "x"), Event("b", "y"), Event("c", "z")
    rule = (b, a, c)
    packet = (Evidence(2, a), Evidence(4, b), Evidence(7, Event("other", "z")))
    assert solve(rule, ()) == Assessment("incomplete", (), ("b", "a", "c")), "空交接"
    assert solve(rule, packet) == Assessment("incomplete", (4, 2), ("c",)), "缺一项"
    assert solve(rule, packet + (Evidence(9, c),)) == Assessment("supported", (4, 2, 9)), "顺序"
    wrong = (Evidence(1, Event("a", "X")), Evidence(3, Event("b", "n")))
    assert solve(rule, wrong) == Assessment("conflict", (3, 1)), "反证优先"
    assert solve(rule, wrong[:1] + packet[1:]) == Assessment("conflict", (1,)), "只引反证"
