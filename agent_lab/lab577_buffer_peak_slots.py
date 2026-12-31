"""LAB-577 满员批次无法换位，在哪里临时借一个名额最省费用？

batches 按时刻严格递增，每项为 (非负毫秒时刻, 正整数名额)。
old 和 target 按同一分片顺序给出原计划与目标时刻，None 表示
未安排。两份计划均可行，已安排分片不会取消。无需完成前题。

每个变化的分片必须一次直接移到目标批次，目标先占空位再释放旧
名额。新增分片只占位。禁止调整目标、同时交换或借用其他中转批次。
prices 将允许扩容的批次时刻映射到正整数费用。每个可选批次至多
借一个名额，切换前一次选定，全部完成后归还，不得跨批次转借。

返回 (最低总费用, 所选批次时刻升序元组)。要求存在一种逐条切换
顺序，费用相同选字典序最小的元组。无需借用返回 (0, ())，所有
允许的名额都借来仍无法完成则返回 None。只给建议，不修改输入。

分片与批次各至多十万，名额可达 10**15。要求近线性时间与线性
空间，禁止枚举借用组合或切换排列。提示　类比 Go 中用并查集
划分资源池。只考虑实际换位，哪些批次之间可以传递空位？若一组
批次全部满员，目标仍可行意味着组内流入量与流出量有什么关系？
复盘　两个交换环共用一个批次时，是否必须分别借一个名额？
"""

HOOK = "buffer_peak_slots"
Plan = tuple[int | None, ...]


def solve(
    batches: tuple[tuple[int, int], ...], old: Plan, target: Plan, prices: dict[int, int],
) -> tuple[int, tuple[int, ...]] | None:
    raise NotImplementedError("TODO LAB-577")


def check():
    def run(slots, old, target, prices, expected):
        before = prices.copy()
        assert solve(slots, old, target, prices) == expected
        assert prices == before

    run((), (), (), {}, (0, ()))
    run(((0, 1),), (0, None), (0, None), {}, (0, ()))
    run(((0, 2), (4, 1)), (None, 0, 4), (0, 4, 0), {}, (0, ()))
    run(((0, 1), (4, 1), (8, 10**15)), (0, 4), (4, 0), {8: 1}, None)
    slots = ((0, 1), (4, 2), (8, 1))
    old, target = (0, 4, 4, 8), (4, 0, 8, 4)
    run(slots, old, target, {0: 5, 4: 9, 8: 2}, (2, (8,)))
    run(slots, old, target, {8: 2, 0: 2}, (2, (0,)))
    run(slots, old, target, {4: 3}, (3, (4,)))
    split = ((0, 1), (4, 1), (8, 1), (9, 1))
    old, target = (8, 9, 4, 0), (9, 8, 0, 4)
    run(split, old, target, {0: 1, 4: 2}, None)
    run(split, old, target, {0: 5, 4: 2, 9: 3, 8: 3}, (5, (4, 8)))
    run(((0, 1), (4, 2), (8, 1)), (0, 4, 8, 4), (4, 0, 8, 4), {0: 4, 8: 1}, (4, (0,)))
