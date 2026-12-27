"""LAB-98 · 给每个结论列出仍需取得的证据，拒绝已被推翻的说法。

rule.requires 是一组同时成立的条件，非空且工具名唯一。events 按时间排列。
每个工具只看最后一条观察。只要一项已观察的值不符，返回 Finding("blocked", (), ())，
即使还有其他项未查。否则若有缺项，返回 pending 和缺失工具名元组，引用为空。
全部满足时返回 supported，缺项为空，引用为各条件对应的原始位置，从 1 开始。
缺项和引用均按 requires 顺序。无关工具不参与判断，但占据原始位置。
提示　像 Java 规则引擎那样区分未知和明确不成立。先想清楚两者何时值得继续查。
复盘　如果只保存工具值而丢掉原始位置，报告如何证明自己引用的是最新观察？
"""

from .casework import Finding, Rule
from .runtime import Event

HOOK = "evaluate"


def solve(rule: Rule, events: tuple[Event, ...]) -> Finding:
    raise NotImplementedError("TODO LAB-98")


def check():
    a, b, c = Event("a", "yes"), Event("b", "ok"), Event("c", "")
    rule = Rule("sample", (b, a, c))
    other = Event("a", "no")
    assert solve(rule, ()) == Finding("pending", ("b", "a", "c"), ())
    assert solve(rule, (a,)) == Finding("pending", ("b", "c"), ())
    assert solve(rule, (a, other)) == Finding("blocked", (), ()), "矛盾优先"
    assert solve(rule, (other, c, b, Event("x", "ok"), a)) == Finding("supported", (), (3, 5, 2))
    assert solve(rule, (a, b, c, a)) == Finding("supported", (), (2, 4, 3))
    assert solve(rule, (a, b, c, other)) == Finding("blocked", (), ())
