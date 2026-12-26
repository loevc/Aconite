"""LAB-12 · 在一张依赖图里找出现在就能执行的步骤。

输入是合法的无环计划和成功完成的工具名集合。每个工具在计划中只有一个节点。
返回所有未完成且前置步骤均已成功的工具名元组，保持计划声明顺序。
一次只看当前快照。此轮新就绪的节点尚未执行，不能让它的下游提前就绪。
提示　类比构建系统的任务队列。区分已入队与已成功的任务。
复盘　为什么执行历史不能用模型看到的最后两条观察来代替？
"""

from .planning import DIAGNOSIS, Step

HOOK = "ready"


def solve(plan: tuple[Step, ...], done: frozenset[str]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-12")


def check():
    assert solve((), frozenset()) == (), "空图"
    assert solve(DIAGNOSIS, frozenset()) == ("status",), "入口不一定在第一行"
    assert solve(DIAGNOSIS, frozenset({"status"})) == ("disk", "logs"), "同层顺序"
    assert solve(DIAGNOSIS, frozenset({"status", "disk", "logs"})) == (), "全部完成"
    graph = (Step("join", ("b", "a")), Step("b"), Step("a"), Step("tail", ("join",)))
    assert solve(graph, frozenset()) == ("b", "a"), "不能提前解锁"
    assert solve(graph, frozenset({"b"})) == ("a",), "等齐依赖"
    assert solve(graph, frozenset({"a", "b"})) == ("join",), "汇合"
    assert solve(graph, frozenset({"a", "b", "join"})) == ("tail",), "最后一步"
