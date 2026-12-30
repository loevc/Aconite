"""LAB-495 为一批历史诊断选择统一宽限期，怎样权衡注销次数和空闲占用？

events 是单读者按时间非降序排列的 (时刻, 新增登记, 释放登记)。
块用 (编号, 代次) 标识。初始没有登记，逻辑申请与释放合法交替，
结束时可能仍有活跃块。rates 给出每块每单位空闲时间的非负整数成本。
fee 是每次实际注销的非负整数费用。只计算这两类成本。

选一个 0 到 limit（含）之间的整数宽限期 g。每次逻辑释放后开始
计空闲费。若同一块在 g 以内再次申请（含截止时刻），只计到再次
申请为止，免去这次注销。否则计满 g 并注销，包括最后一次释放后
没有新申请的情形。活跃期间免费。时间、limit 都是非负整数。

返回 (所选 g, 最低总成本, 实际注销次数)，同成本优先更短的 g。
无需完成 LAB-494。limit 可能达到 10**12，请避免逐单位试算。

提示　像分析 Go 连接池的空闲超时一样，先整理同一块的复用间隔。
观察两次相邻的注销次数变化之间，空闲费如何变化。相等间隔要一起算。
复盘　为什么历史最优值不一定适合下一批工单？
"""

HOOK = "choose_receipt_grace"
Block = tuple[int, int]
Batch = tuple[Block, ...]
Event = tuple[int, Batch, Batch]


def solve(events: tuple[Event, ...], rates: dict[Block, int], fee: int, limit: int
          ) -> tuple[int, int, int]:
    raise NotImplementedError("TODO LAB-495")


def check():
    a, b = (4, 2), (4, 3)
    rates = {a: 1, b: 2}
    events = ((0, (a,), ()), (1, (), (a,)), (3, (b,), ()), (4, (), (b,)))
    assert solve((), {}, 9, 12) == (0, 0, 0)
    assert solve(events, rates, 9, 12) == (0, 18, 2)
    cycle = ((0, (a,), ()), (1, (), (a,)), (4, (a,), ()), (5, (), (a,)))
    assert solve(cycle, rates, 6, 9) == (0, 12, 2)
    assert solve(cycle, rates, 7, 2) == (0, 14, 2)
    assert solve(cycle, rates, 7, 3) == (3, 13, 1)
    assert solve(cycle[:-1], rates, 7, 9) == (3, 3, 0)
    assert solve(cycle, {a: 0}, 0, 3) == (0, 0, 2)
    assert solve(cycle, {a: 0}, 1, 3) == (3, 1, 1)
    c = (8, 1)
    shared = ((0, (a, c), ()), (1, (), (a, c)), (3, (a, c), ()),
              (4, (), (a, c)), (9, (a,), ()), (10, (), (a,)))
    assert solve(shared, {a: 1, c: 2}, 10, 10) == (2, 44, 3)
    assert solve(shared, {a: 1, c: 2}, 13, 10) == (5, 52, 2)
    assert solve(cycle[:2] + ((1, (a,), ()),), rates, 9, 0) == (0, 0, 0)
    far = 10**12
    assert solve(cycle[:2] + ((far + 1, (a,), ()),), rates, far + 1, far) == (far, far, 0)
