"""LAB-547 Agent 给出最低费用复查计划，能否不重跑搜索就验证它？

costs 将非负证据编号映射到正整数复查费。plan 是拟暂不采纳的
编号元组。feasible 接收仍采纳的编号 frozenset，判断报告是否可行。
若某组证据已矛盾，其任何超集也矛盾。回调确定，异常原样传播。
无需完成 LAB-546。

proof 是一次性证明记录流，每项为 (非空矛盾集合, 正 Fraction 份额)。
每组必须单独核实为矛盾。对每个编号，包含它的所有组的份额之和
不能超过该编号复查费。只要约束成立，全部份额之和就是费用下界。
同一组可拆成多笔，重复份额都要计入，每个集合最多调用一次回调。

若计划有重复编号、计划或证明引用未知编号、计划移除后仍不可行，
或证明违反上述条件，返回 "invalid"。不要把未知编号传给回调。
其余情况若下界等于计划费用返回 "optimal"，否则返回 "inconclusive"。
只核验总费用，不判断同价方案的顺序。禁止浮点近似和枚举其他计划。

提示　类比 Go 中按资源维护累计用量。每个可行计划都得从每组矛盾
中移走至少一条证据。复盘　为什么同一编号所属的多个组不能各自
用足它的全部费用？为什么下界偏低时不能断言计划一定更贵？
"""

from collections.abc import Callable, Iterable
from fractions import Fraction

HOOK = "verify_peak_cost"
Group = frozenset[int]


def solve(
    costs: dict[int, int], plan: tuple[int, ...], proof: Iterable[tuple[Group, Fraction]],
    feasible: Callable[[Group], bool],
) -> str:
    raise NotImplementedError("TODO LAB-547")


def check():
    a, b = frozenset({1, 2}), frozenset({2, 3})
    costs = {1: 2, 2: 3, 3: 2}
    f = Fraction
    valid = ((a, f(1, 2)), (b, f(3, 2)), (a, f(1)))

    def run(plan, proof, expected):
        calls = set()

        def feasible(group):
            assert isinstance(group, frozenset) and group <= costs.keys() and group not in calls
            calls.add(group)
            return not (a <= group or b <= group)

        assert solve(costs, plan, iter(proof), feasible) == expected
        if expected != "invalid":
            assert calls == {frozenset(costs).difference(plan)} | {g for g, _ in proof}

    run((2,), valid, "optimal")
    run((2,), valid[:2], "inconclusive")
    run((1, 3), valid, "inconclusive")
    run((1,), (), "invalid")
    run((2, 2), valid, "invalid")
    run((9,), (), "invalid")
    run((2,), ((a, f(2)), (b, f(2))), "invalid")
    run((2,), ((a, f(3)),), "invalid")
    run((2,), ((frozenset({1}), f(1)),), "invalid")
    run((2,), ((frozenset({9}), f(1)),), "invalid")
    run((2,), ((frozenset(), f(1)),), "invalid")
    for amount in (f(0), f(-1), f(1, 10**30)):
        run((2,), valid + ((a, amount),), "invalid")
    assert solve({}, (), iter(()), lambda group: True) == "optimal"
