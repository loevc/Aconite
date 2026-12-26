"""LAB-14 · 让独立分支继续，阻断失败节点的所有下游。

输入是合法无环计划和已耗尽重试的节点名集合，失败节点一定属于图。
按计划声明顺序返回所有直接或间接依赖任一失败节点的节点名元组。
失败节点自身不列入结果，即使它也依赖另一个失败节点。任何一个前置失败就足够阻断。
提示　类比 CI 流水线，追踪依赖的反方向。声明顺序可能和传播方向相反。
复盘　为什么超时后还有重试机会时不能立即传播失败？
"""

from .planning import DIAGNOSIS, Step

HOOK = "blocked"


def solve(plan: tuple[Step, ...], failed: frozenset[str]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-14")


def check():
    assert solve(DIAGNOSIS, frozenset()) == (), "正常运行"
    assert solve(DIAGNOSIS, frozenset({"disk"})) == (), "叶子失败"
    assert solve(DIAGNOSIS, frozenset({"status"})) == ("disk", "logs"), "入口失败"
    graph = (Step("tail", ("join",)), Step("join", ("a", "b")), Step("b"),
             Step("a", ("root",)), Step("root"), Step("free"))
    assert solve(graph, frozenset({"root"})) == ("tail", "join", "a"), "多跳逆序"
    assert solve(graph, frozenset({"a", "b"})) == ("tail", "join"), "合并重复影响"
    assert solve(graph, frozenset({"root", "a"})) == ("tail", "join"), "排除失败节点"
    assert solve(graph, frozenset({"b"})) == ("tail", "join"), "部分依赖失败"
