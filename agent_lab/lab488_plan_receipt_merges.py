"""LAB-488 一次最多打开三路输入，四份归档应该先合并几份？

weights 按来源编号给出各路归档的非负整数大小，原始编号从 0 开始。
每步选择 2 到 fan_in 路（fan_in >= 2），移除这些输入并生成一路新归档。
第 i 步（从 0 开始）的输出编号固定为 len(weights) + i。每步的费用
和输出大小都按输入大小之和估算，不提前抵扣 LAB-487 可能去掉的重复项。

返回 (最小累计费用, 步骤元组)，每步为输入编号元组。直到只剩一路，
空输入和单路均无需操作。要求采用以下统一的最优方案，便于复现实验。
仅第一步允许少于 fan_in 路，使后续每一步都恰好合并 fan_in 路。
每步从现有输入中按 (大小, 编号) 升序选取，并按此顺序记录编号。
无需打开归档，不能创建虚拟来源或按 fan_in 的大小分配空间。

提示　类比 Java 的 PriorityQueue 与多叉哈夫曼树。每合并 m 路，
待处理数量减少多少？从最终只剩一路反推第一步需要消去多少路。
要求时间 O(n log n)，空间 O(n)。无需完成 LAB-487。
复盘　如果两路内容大量重叠，实际输出远小于估计，原计划还一定最优吗？
"""

HOOK = "plan_receipt_merges"


def solve(weights: tuple[int, ...], fan_in: int) -> tuple[int, tuple[tuple[int, ...], ...]]:
    raise NotImplementedError("TODO LAB-488")


def check():
    assert solve((), 3) == (0, ())
    assert solve((7,), 2) == (0, ())
    assert solve((6, 1, 2, 1), 3) == (12, ((1, 3), (2, 4, 0)))
    assert solve((4, 1, 3, 2), 2) == (19, ((1, 3), (2, 4), (0, 5)))
    assert solve((0, 0, 0, 0, 0), 3) == (0, ((0, 1, 2), (3, 4, 5)))
    assert solve((1, 1, 1, 1, 1, 1), 4) == (9, ((0, 1, 2), (3, 4, 5, 6)))
    assert solve((9, 1, 4), 10**12) == (14, ((1, 2, 0),))
    n = 2**14
    cost, steps = solve((1,) * n, 2)
    assert cost == 14 * n and len(steps) == n - 1
    assert all(step == (2 * i, 2 * i + 1) for i, step in enumerate(steps))
