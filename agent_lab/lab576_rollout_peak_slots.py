"""LAB-576 扩容后的目标计划可行，怎样逐条切换且始终不超额？

batches 是按时刻严格递增的 (非负毫秒时刻, 扩容后正整数名额)
元组。ids 是互异非负分片编号。old、target 与 ids 对齐，元素为
批次时刻或 None。两份计划都满足容量与时间约束，已安排分片不会
被取消。目标可能来自人工调整，未必最少换位。单练无需完成前题。

每步选择一个尚未切换的分片。目标批次须有空位，切换后再释放旧
批次名额。原先未安排的分片只消耗空位。禁止借用临时批次、同时
交换或拆分操作。返回分片编号元组，恰好包含每个有变化的分片一次，
按该顺序能完成全部切换。任意合法顺序均可，无变化返回 ()，无解
返回 None。只做预演，不修改输入或执行调度。

批次和分片各至多十万，名额可达 10**15。要求平均线性时间和空间，
不得逐名额展开或枚举排列。提示　类比 Go 服务中可转移的资源配额，
从空位角度画有向边。考虑用欧拉路径串起多个环和终点，空位过多
时只需考虑可能用上的部分。复盘　若先给等待者最后一个空位，
为什么原本能逐步完成的交换可能被卡住？
"""

HOOK = "rollout_peak_slots"
Plan = tuple[int | None, ...]


def solve(
    batches: tuple[tuple[int, int], ...], ids: tuple[int, ...], old: Plan, target: Plan,
) -> tuple[int, ...] | None:
    raise NotImplementedError("TODO LAB-576")


def check():
    def run(slots, ids, old, target, possible=True):
        order = solve(slots, ids, old, target)
        if not possible:
            assert order is None
            return
        moves = {i: (a, b) for i, a, b in zip(ids, old, target, strict=True) if a != b}
        assert isinstance(order, tuple) and len(order) == len(moves)
        assert all(type(i) is int for i in order) and set(order) == moves.keys()
        free = dict(slots)
        for t in old:
            if t is not None:
                free[t] -= 1
        for i in order:
            src, dst = moves[i]
            assert free[dst] > 0, f"分片 {i} 的目标批次没有空位"
            free[dst] -= 1
            if src is not None:
                free[src] += 1

    run((), (), (), ())
    run(((0, 1),), (0, 1), (0, None), (0, None))
    run(((0, 1), (4, 1)), (1, 2), (0, 4), (4, 0), False)
    run(((0, 2), (4, 1)), (0, 8, 2), (None, 0, 4), (0, 4, 0))
    run(((0, 1), (4, 1), (8, 2)), (1, 2, 3, 4), (0, 4, 8, None), (4, 8, 8, 0))
    run(((0, 1), (4, 1), (8, 2)), (1, 2, 3), (0, 4, None), (4, 0, 8), False)
    run(((0, 3), (4, 2), (8, 1)), (1, 2, 3, 4, 5, 6),
        (0, 0, 4, 4, 8, None), (4, 4, 0, 8, 0, 0))
    run(((0, 10**15), (4, 2)), (9, 1, 2), (4, None, None), (0, 0, 4))
