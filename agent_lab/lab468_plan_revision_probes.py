"""LAB-468 允许多试写一次，反而能减少最坏情况下的总开销吗？

批次有 n = len(costs) 行，首错下标可能是 0 到 n-1，也可能全部成功。
试写前 k 行（1 <= k <= n），只报告成功或约束失败。每次试写都会
回滚，下一次从头开始。无论结果如何，本次按 costs[k-1] 计费，
它已是整个前缀的费用。各项为非递减正整数。无需连接数据库。

最多试写 rounds 次。允许根据前几次结果改变下一次试写长度，必须
能区分全部 n+1 种结果。返回 (最小的最坏总费用, 首次试写长度)。
有多种最优方案时首轮选最短前缀。次数不足返回 None，空批次返回
(0, None)。0 <= n <= 40，0 <= rounds <= 40。无需完成 LAB-467。

提示　类比 Go 后端为诊断请求预留最坏情况下的额度。把全部成功
记作下标 n，画出试写成功和失败后仍可能的下标范围。考虑缓存
相同候选区间和剩余次数的规划结果。预算不足以确认首错时不要猜。
复盘　为什么首轮选择便宜的短前缀，可能让后续昂贵的试写变多？
"""

HOOK = "plan_revision_probes"


def solve(costs: tuple[int, ...], rounds: int) -> tuple[int, int | None] | None:
    raise NotImplementedError("TODO LAB-468")


def check():
    assert solve((), 0) == (0, None)
    assert solve((), 4) == (0, None)
    assert solve((5,), 0) is None
    assert solve((5,), 1) == (5, 1)
    assert solve((1, 2, 3, 4), 2) is None
    assert solve((1, 2, 3, 4), 3) == (7, 3)
    assert solve((1, 1, 1, 1, 1), 3) == (3, 2)
    assert solve((1, 2, 30, 40, 100), 3) == (140, 4)
    costs = tuple(range(1, 8))
    assert solve(costs, 3) == (17, 4)
    assert solve(costs, 4) == (15, 6)
    assert solve(costs, 40) == (15, 6)
    assert solve(tuple(range(1, 32)), 7) == (113, 24)
    assert solve((10**18,) * 7, 3) == (3 * 10**18, 4)
