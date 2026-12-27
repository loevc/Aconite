"""LAB-159 · 证据撤回后重算仍然成立的结论。

facts 只含当前有效的原始证据 ID，与规则结论 ID 不重叠。每条规则的
needs 非空，全部前提都有依据时才能支持 claim。同一结论可以有多条
规则，满足任意一条即可。前提可引用其他结论。未知前提不成立。
仅返回从 facts 有限次推导出的结论 frozenset，不包含原始证据。
规则可能乱序、重复或成环。无外部依据的循环不能互相证明。
提示　类比 Go 中从一批已就绪节点出发的任务队列，留意何时停止。
复盘　为什么简单地递归删除被撤回证据的所有后继会误删有效结论？
"""

from .corrections import Rule

HOOK = "derive_claims"


def solve(facts: frozenset[str], rules: tuple[Rule, ...]) -> frozenset[str]:
    raise NotImplementedError("TODO LAB-159")


def check():
    rules = (Rule("c", frozenset({"a", "b"})), Rule("a", frozenset({"b"})),
             Rule("b", frozenset({"a"})), Rule("a", frozenset({"x", "y"})),
             Rule("b", frozenset({"z"})), Rule("d", frozenset({"d"})))
    assert solve(frozenset({"x"}), rules) == frozenset()
    assert solve(frozenset({"x", "y"}), rules) == frozenset({"a", "b", "c"})
    assert solve(frozenset({"z"}), rules[::-1] + rules) == frozenset({"a", "b", "c"})
    result = solve(frozenset({"unused"}), ())
    assert isinstance(result, frozenset) and not result
    assert solve(frozenset({"b0"}), (Rule("a", frozenset({"b0"})), rules[0])) == frozenset({"a"})
