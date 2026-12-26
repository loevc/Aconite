"""LAB-64 · 只约束有依赖的成功观察，避免误判等价方案。

每条规则 (before, after) 要求每次出现 after 之前都已有一次 before。
events 按时间排列，只含成功观察。缺少 after 时该规则不违规，缺少必需观察
由下一题评估。规则唯一，两个名字不同。按规则输入顺序返回违规规则元组，
每条最多一次，即使后来补做了 before 也不能消除之前的违规。
提示　想想 Go 中测试并发任务时，哪些事件必须存在 happens-before 关系。
复盘　如果依赖要求每次调用前都重新检查一次，这套规则还够用吗？
"""

from .runtime import Event

HOOK = "violations"


def solve(events: tuple[Event, ...], rules: tuple[tuple[str, str], ...]) -> tuple[tuple[str, str], ...]:
    raise NotImplementedError("TODO LAB-64")


def check():
    a, b, c = (Event(name, "ok") for name in "abc")
    rules = (("a", "c"), ("a", "b"), ("b", "c"))
    assert solve((), rules) == ()
    assert solve((a, b, c, b), rules) == (), "允许复用前置观察"
    assert solve((b, b, a, c), rules) == (("a", "b"),), "后补无效"
    assert solve((b, c), rules) == rules[:2], "按规则顺序输出"
    assert solve((c,), rules) == (rules[0], rules[2]), "缺少后件不违规"
    assert solve((a, c, b), rules[:2]) == (), "允许换序"
    assert solve((b,), ()) == ()
