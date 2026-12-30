"""LAB-496 历史选出的宽限期，用在下一批诊断上还能省钱吗？

batches 是按时间排列的独立批次。每批为 (时刻, 新增块元组, 释放块元组)
组成的事件序列，块为 (编号, 代次)。事件时间非降序，使用全局时钟。
各批从空登记开始，申请与释放合法，批末全部释放。相邻非空批之间
间隔大于所有候选宽限期，空批也占一个批次。window 为正整数。

从下标 window 开始，按顺序为每批调用一次 choose(history)，仅传入
紧邻的前 window 批按原顺序拼接的事件元组。回调返回非负整数宽限期 g。
不得使用当前批或未来数据调参。若历史不足，返回空元组，不调用回调。

只在当前批计费。每次释放后若同一块在 g 以内重新申请（含截止时刻），
只按实际间隔乘 rates[块] 计空闲费。否则计满 g 并收一次注销费 fee，
包括批末最后一次释放。单价均为非负整数。基线固定为 g=0，同一
时刻释放又申请仍可复用。每批返回 (批下标, g, 实际成本, 基线成本)，
所有行按时间组成元组。无需完成 LAB-495。

提示　类比按日重放 Go 服务的访问日志。先记录调参函数能看见哪些行，
再用同一批事件分别评估两个策略。复盘　若先用全部批次选择 g，
再回头评估每一批，会把哪些当时未知的信息带入结果？
"""

from collections.abc import Callable

HOOK = "backtest_receipt_grace"
Block = tuple[int, int]
Batch = tuple[Block, ...]
Events = tuple[tuple[int, Batch, Batch], ...]


def solve(batches: tuple[Events, ...], window: int, rates: dict[Block, int], fee: int,
          choose: Callable[[Events], int]) -> tuple[tuple[int, int, int, int], ...]:
    raise NotImplementedError("TODO LAB-496")


def check():
    a, b = (4, 2), (4, 3)
    rates = {a: 2, b: 1}
    first = ((0, (a,), ()), (1, (), (a,)))
    second = ((10, (b,), ()), (11, (), (b,)))
    third = ((20, (a, b), ()), (21, (), (a, b)), (23, (a,), ()), (24, (), (a,)))
    last = ((40, (b,), ()), (41, (), (b,)), (41, (b,), ()), (42, (), (b,)))
    seen = []

    def choose(history):
        seen.append(history)
        return (2, 0, 3)[len(seen) - 1]

    assert solve((first, second), 2, rates, 10, choose) == ()
    assert not seen
    rows = solve((first, second, third, (), last), 2, rates, 10, choose)
    assert seen == [first + second, second + third, third]
    assert rows == ((2, 2, 30, 30), (3, 0, 0, 0), (4, 3, 13, 10))
    assert solve(((), third), 1, rates, 10, lambda history: 1) == ((1, 1, 35, 30),)
