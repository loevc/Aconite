"""LAB-18 · 独立复核一份请求发布的分析草稿。

按优先级返回一个动作。引用不是正整数（True 也不行）、重复或不在本次交接中，
返回 reject。引用合法但 verdict 不是 supported 或 missing 非空，返回 hold。
其余情况按 refs 顺序回查原始 Event，恰好逐项等于非空 expected 才返回 publish，
否则返回 reject。packet 的引用和工具均唯一。不能调用分析器或依赖它的内部状态。
提示　把草稿视为另一个服务提交的发布请求，检查来源、状态和内容三个维度。
复盘　两名角色都同意同一份错误的采集结果，复核能发现吗？
"""

from .runtime import Event
from .team import Assessment, Evidence

HOOK = "review"


def solve(expected: tuple[Event, ...], packet: tuple[Evidence, ...], draft: Assessment) -> str:
    raise NotImplementedError("TODO LAB-18")


def check():
    a, b = Event("a", "x"), Event("b", "y")
    packet = (Evidence(1, b), Evidence(5, a))
    rule = (a, b)
    assert solve(rule, packet, Assessment("supported", (5, 1))) == "publish", "回查顺序"
    for refs in ((1, 5), (5, 5), (5,), (), (5, 2), (5, True), (5, 1.0)):
        assert solve(rule, packet, Assessment("supported", refs)) == "reject", refs
    assert solve(rule, packet, Assessment("conflict", (1,))) == "hold", "冲突"
    assert solve(rule, packet, Assessment("supported", (5, 1), ("a",))) == "hold", "有缺口"
    assert solve(rule, packet, Assessment("incomplete", (9,))) == "reject", "引用优先"
    changed = (Evidence(1, Event("b", "n")), Evidence(5, a))
    assert solve(rule, changed, Assessment("supported", (5, 1))) == "reject", "值已改变"
