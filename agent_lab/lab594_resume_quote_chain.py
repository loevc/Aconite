"""LAB-594 补查中断后，能否从重复投递的回执中恢复下一步？

固定快照、非负费用上限 cap 和总查询预算 budget。N 个撤回范围
由小到大严格嵌套，下标从 0 开始。范围扩大时精确增量不降，
无解 None 视为正无穷。增量不超过 cap 为 safe，否则为 risk。
开始时全部 unknown，无其他先验。无需完成 LAB-593。

每次查当前未知段的中位下标，偶数选靠前的一项。得到安全结论
就向更小范围传播，风险结论向更大范围传播。journal 是一次性
回执流，每项 (下标, 精确增量或 None)。字段是整数或约定的 None。
首次出现的下标按实际查询顺序投递。完全相同的回执可在之后任意
时刻重投，含预算耗尽或全部确定后，重投不增加开销。

回执越界、负增量、重复值冲突、首次投递偏离查询顺序、超预算
或所有精确值无法同时满足单调性，均抛 ValueError。必须核对
整个日志，包括尾部。无需执行新查询。返回 (按下标排列的状态
元组, 剩余预算, 下一查询下标)，不能继续时下标为 None。
N 和 budget 为非负整数。M 条回执，时间 O(N+M)，空间 O(N+1)。

提示　类比 Go 消费者用业务键去重，区分从未收到与已收到无解。
回放时保留两侧精确值约束，不能只看 safe 和 risk 两个标签。
复盘　两个读数同为安全，为什么仍可能说明日志来自不同快照？
"""

from collections.abc import Iterable

HOOK = "resume_quote_chain"


def solve(
    n: int, cap: int, budget: int, journal: Iterable[tuple[int, int | None]],
) -> tuple[tuple[str, ...], int, int | None]:
    raise NotImplementedError("TODO LAB-594")


def check():
    s, u, r = "safe", "unknown", "risk"
    assert solve(0, 7, 2, iter(())) == ((), 2, None)
    assert solve(6, 7, 3, iter(())) == ((u,) * 6, 3, 2)
    assert solve(1, 7, 0, iter(())) == ((u,), 0, None)
    assert solve(6, 7, 2, iter(((2, 8),))) == ((u, u, r, r, r, r), 1, 0)
    rows = ((2, 7), (4, None), (2, 7), (4, None))
    assert solve(6, 7, 3, iter(rows)) == ((s, s, s, u, r, r), 1, 3)
    assert solve(6, 7, 2, iter(rows)) == ((s, s, s, u, r, r), 0, None)
    assert solve(6, 7, 5, iter((*rows, (3, 8), (2, 7)))) == ((s, s, s, r, r, r), 2, None)
    assert solve(3, 7, 2, iter(((1, None), (0, None), (1, None)))) == ((r, r, r), 0, None)

    def reject(rows, budget=3):
        try:
            solve(6, 7, budget, iter(rows))
        except ValueError:
            return
        raise AssertionError(f"应拒绝回执 {rows}")

    for bad in (((-1, 0),), ((6, 1),), ((2, -1),), ((3, 4),),
                ((2, 7), (4, 9), (2, 6)), ((2, 7), (4, 6)),
                ((2, 8), (0, None)), ((2, 7), (4, 9), (3, 10)),
                ((2, None), (0, 2), (1, 3), (2, 9))):
        reject(bad)
    reject(((2, 7), (4, 8)), budget=1)
