"""LAB-441 每轮只补一个令牌，怎样让双路缺口最终得到处理？

只调度 LAB-440 窗口的第一个缺口。cost 为 1 或 2，表示缺少几路通知。
令牌桶每 period 个时钟单位产生 1 个令牌，容量 capacity。state 是
(上次结算时刻, 整数余额, 已累计但不足一个令牌的时长)。所有参数为整数，
时刻非负，period 和 capacity 为正，余额在 [0, capacity] 内，累计时长在
[0, period) 内。满桶的累计时长为 0。输入可信。

返回 (状态, 新 state, 下次唤醒时刻或 None)。先结算再决定能否扣费。
时钟回退时沿用上次结算时刻，不能重复计时。结算后若达到容量，丢弃
所有超额令牌和零头，即使本轮马上扣费也如此。否则保留不足一枚的时长。
余额足够则一次扣除 cost，返回 ready 和 None。余额不足则不扣费，
返回 wait 和最早能付清的绝对时刻，假设此后没有其他消费。
若容量小于 cost，仍要结算，返回 blocked 和 None，避免永远定时重试。

时刻可达 10**15，不能按时钟单位循环或使用浮点数。
提示　类比 Go 定时器。反复提前唤醒时，若每次都抹掉小数部分，双路请求
可能永远得不到第二枚令牌。试着用整数除法和余数记录进度。
复盘　两个副本共享这个桶时，怎样避免一个副本持续抢走刚产生的令牌？
"""

HOOK = "schedule_restore_credit"
State = tuple[int, int, int]


def solve(state: State, now: int, period: int, capacity: int,
          cost: int) -> tuple[str, State, int | None]:
    raise NotImplementedError("TODO LAB-441")


def check():
    first = solve((0, 0, 0), 3, 5, 2, 2)
    assert first == ("wait", (3, 0, 3), 10)
    assert solve(first[1], 3, 5, 2, 2) == first
    assert solve(first[1], 1, 5, 2, 2) == first
    second = solve(first[1], 6, 5, 2, 2)
    assert second == ("wait", (6, 1, 1), 10)
    assert solve(second[1], 10, 5, 2, 2) == ("ready", (10, 0, 0), None)
    assert solve(second[1], 5, 5, 2, 1) == ("ready", (6, 0, 1), None)
    assert solve((1, 0, 2), 6, 4, 3, 1) == ("ready", (6, 0, 3), None)
    assert solve((0, 1, 0), 6, 5, 2, 1) == ("ready", (6, 1, 0), None)
    assert solve((0, 0, 0), 7, 5, 1, 2) == ("blocked", (7, 1, 0), None)
    assert solve((0, 0, 0), 10**15, 3, 4, 2) == ("ready", (10**15, 2, 0), None)
