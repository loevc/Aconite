"""LAB-550 等比缩放留下闲置额度，重新分配份额能证明多高的费用下界？

本题只处理二分图。left 和 right 分别给出两侧证据编号及其正整数
复查费，编号全局唯一。pairs 按输入顺序列出互异的 (左编号, 右编号)
矛盾对，每对已经核验。无需完成 LAB-549。

返回与 pairs 等长的非负整数元组，每项是对应矛盾对分得的份额。
一份额度同时占用两个端点各一份费用。每个编号承担的总份额不能
超过其复查费。在此条件下最大化所有份额之和，允许任意最优分配。
零份额仅用来对齐位置，交给证明核验器前应省略。不得修改输入。

至多 200 个编号、2000 对矛盾，费用可达 10**15，不能按费用逐份
分配。提示　类比 Go 中带容量的网络流，用额外起点和终点表达两侧
额度。复盘　若先分给某对的份额挡住了两条路，如何撤销部分分配？
"""

HOOK = "rebalance_peak_proof"
Pair = tuple[int, int]


def solve(
    left: dict[int, int], right: dict[int, int], pairs: tuple[Pair, ...],
) -> tuple[int, ...]:
    raise NotImplementedError("TODO LAB-550")


def check():
    def run(left, right, pairs, expected):
        before = left.copy(), right.copy()
        result = solve(left, right, pairs)
        assert (left, right) == before
        assert isinstance(result, tuple) and len(result) == len(pairs)
        remaining = left | right
        for (a, b), amount in zip(pairs, result, strict=True):
            assert type(amount) is int and amount >= 0
            remaining[a] -= amount
            remaining[b] -= amount
        assert all(v >= 0 for v in remaining.values())
        assert sum(result) == expected

    run({}, {}, (), 0)
    run({0: 7}, {2: 3, 1: 2}, ((0, 2), (0, 1)), 5)
    run({1: 2, 2: 2}, {3: 2, 4: 2}, ((1, 3), (1, 4), (2, 3)), 4)
    run({1: 3, 2: 2}, {3: 4, 4: 1}, ((1, 3), (2, 3), (1, 4)), 5)
    run({1: 9, 2: 1}, {3: 1, 4: 9}, ((2, 4), (1, 3)), 2)
    run({1: 3, 2: 3}, {3: 2, 4: 2}, ((1, 3), (2, 4), (1, 4), (2, 3)), 4)
    n = 10**15
    run({1: n, 2: n}, {3: n, 4: n}, ((1, 3), (1, 4), (2, 3)), 2 * n)
