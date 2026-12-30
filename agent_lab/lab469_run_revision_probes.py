"""LAB-469 试写超时且已计费，Agent 还能承诺找到首错吗？

首错的候选下标为 0 到 n（含两端），n = len(costs) 代表全部成功。
costs[k-1] 是从头试写 k 行的总价，为非递减正整数。rounds 和 budget
分别是可用次数与费用上限，均非负。返回 (候选下界, 候选上界, 已花费用)。

只要候选未唯一且还有次数，就调用一次 plan(局部费用元组, 剩余次数)。
候选为 [lo, hi] 时，能区分候选的试写长度为 lo+1 到 hi，按此顺序
传入原价。规划器遵循 LAB-468，返回 (最坏总费用, 从 1 开始的局部长度)
或 None。无方案或剩余预算不足以覆盖整个方案时立即停止，不试写。

获准后调用 probe(原批次前缀长度)。True 表示前缀成功，False 表示
约束失败，None 表示超时且没有证据。三者都消耗一次和本次原价。
试写已由回调回滚，超时不改变候选范围。按新状态重新规划，不重复
扣除预留额度。候选唯一或次数用尽后不再调用任何回调。

提示　类比 Go 客户端超时后重试。分别记录本地数组下标、原请求长度
和实际账单。无需完成 LAB-468，验收提供固定规划结果。
复盘　如果重试时批次内容已改变，之前缩小的范围还可信吗？
"""

from collections.abc import Callable

HOOK = "run_revision_probes"
Planner = Callable[[tuple[int, ...], int], tuple[int, int] | None]


def solve(costs: tuple[int, ...], rounds: int, budget: int, plan: Planner,
          probe: Callable[[int], bool | None]) -> tuple[int, int, int]:
    raise NotImplementedError("TODO LAB-469")


def check():
    def run(costs, rounds, budget, script, expected):
        events = iter(script)

        def call(*args):
            event = next(events, None)
            assert event is not None and args == event[:-1], (args, event)
            return event[-1]

        def plan(local, left):
            return call(local, left)

        assert solve(costs, rounds, budget, plan, lambda k: call(k)) == expected
        assert next(events, None) is None

    prices = (2, 4, 7)
    run((), 2, 9, [], (0, 0, 0))
    run(prices, 0, 9, [], (0, 3, 0))
    run(prices, 1, 99, [(prices, 1, None)], (0, 3, 0))
    run(prices, 2, 10, [(prices, 2, (11, 2))], (0, 3, 0))
    run(prices, 2, 11, [
        (prices, 2, (11, 2)), (2, True), ((7,), 1, (7, 1)), (3, False),
    ], (2, 2, 11))
    run(prices, 2, 11, [
        (prices, 2, (11, 2)), (2, False), ((2,), 1, (2, 1)), (1, True),
    ], (1, 1, 6))
    run((5,), 2, 9, [((5,), 2, (5, 1)), (1, None), ((5,), 1, (5, 1))], (0, 1, 5))
    run((5,), 3, 10, [
        ((5,), 3, (5, 1)), (1, None), ((5,), 2, (5, 1)), (1, True),
    ], (1, 1, 10))
    run((5,), 1, 5, [((5,), 1, (5, 1)), (1, None)], (0, 1, 5))
