"""LAB-188 比较两份计划在同一请求上的净收益。

possible 非空，每项为一种可能的在线集合。对每个集合分别回放两份计划。
按顺序尝试，发起即扣 costs 中对应费用，首个在线工具成功后加一次 reward 并停止。
空计划收益为零。所有价格与奖励均为非负整数。计划仅含已知工具。
增益为 proposed 净收益减 baseline 净收益。返回最小、最大增益和各自对应的在线集合。
多个集合达到同一端点时选名字排序后元组字典序最小的。输入顺序不限。

提示：像做 Java 新旧实现的差分测试一样，保证一对输入完全相同。
复盘：若两个计划都先调用同一个未知工具，为什么分别取极值再相减会夸大差异？
"""

from .partial_logs import Gain

HOOK = "paired_gain"


def solve(possible: tuple[frozenset[str], ...], baseline: tuple[str, ...],
          proposed: tuple[str, ...], costs: dict[str, int], reward: int) -> Gain:
    raise NotImplementedError("TODO LAB-188")


def check():
    empty, a, b, both = frozenset(), frozenset("a"), frozenset("b"), frozenset("ab")
    costs = {"a": 3, "b": 1, "c": 2}
    old, new = ("a", "b"), ("b", "a")
    assert solve((both, b, a, empty), old, new, costs, 5) == Gain(-1, 3, a, b)
    assert solve((both, a), old, old, costs, 5) == Gain(0, 0, a, a)
    assert solve((a, empty), (), ("a",), costs, 7) == Gain(-3, 4, empty, a)
    c = frozenset("c")
    assert solve((c, empty), ("c", "a"), ("c", "b"), costs, 5) == Gain(0, 2, c, empty)
    assert solve((both,), old, (), costs, 5) == Gain(-2, -2, both, both)
