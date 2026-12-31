"""LAB-551 证明给出了费用下界，Agent 能直接找出等价的复查计划吗？

left、right 将两侧互不重复的非负证据编号映射到正整数复查费。
pairs 是互异的 (左编号, 右编号) 矛盾对，列出了全部矛盾。shares
按相同顺序给出非负整数份额，保证每个编号承担的份额总和不超过
其费用，但份额总和未必最大。单练无需完成 LAB-550。

每对至少选一个端点复查，每个编号只付一次费。若没有费用恰好等于
sum(shares) 的计划，返回 None，交回上游重新分配。若有多个等价
计划，选其中右侧编号集合最小的方案（该集合包含于所有等价方案
的右侧集合），将选中的两侧编号一起升序返回为元组。空计划为 ()。

不得改动输入、重跑最大流或枚举计划。除排序外时间和空间均应与
编号数加矛盾对数成线性关系。提示　类比 Java ArrayDeque 做多源
BFS。从还有余额的左侧出发，考虑网络流的残量图。矛盾对本身没有
容量上限，只有已分配的份额可以撤回。复盘　若能走到还有余额的
右侧，为什么当前下界无法被任何计划取到？
"""

HOOK = "recover_peak_plan"


def solve(
    left: dict[int, int], right: dict[int, int],
    pairs: tuple[tuple[int, int], ...], shares: tuple[int, ...],
) -> tuple[int, ...] | None:
    raise NotImplementedError("TODO LAB-551")


def check():
    assert solve({}, {}, (), ()) == ()
    assert solve({0: 4}, {7: 3}, (), ()) == ()
    assert solve({0: 2}, {7: 2}, ((0, 7),), (2,)) == (0,)
    assert solve({0: 2}, {7: 3}, ((0, 7),), (1,)) is None
    left, right = {1: 1, 2: 2}, {3: 1, 4: 2}
    pairs = ((2, 3), (1, 3), (1, 4))
    assert solve(left, right, pairs, (0, 1, 0)) is None
    assert solve(left, right, pairs, (1, 0, 1)) == (1, 3)
    assert left == {1: 1, 2: 2} and right == {3: 1, 4: 2}
    assert solve({1: 1, 2: 2}, {3: 1, 4: 1}, pairs, (0, 1, 0)) is None
    assert solve({1: 1, 2: 2}, {3: 1, 4: 1}, pairs, (1, 0, 1)) == (1, 3)
    assert solve({1: 1, 2: 2}, {3: 1}, pairs[:2], (0, 1)) == (3,)
    n = 10**15
    assert solve({8: n, 1: n}, {5: n - 1, 7: n}, ((8, 5), (1, 7)), (n - 1, n)) == (1, 5)
