"""LAB-180 用户问“磁盘现在还满吗”，能否引用最近的观测？

输入为 179 收紧后的所有候选，时间不晚于 now，limit 是允许的最大年龄，均为整数毫秒。
年龄等于上限仍可用。按下列优先级返回 Decision，补查时只填 reason。
missing 无候选。expired 所有可能的最新时刻都过期。uncertain 既可能过期又可能有效。
conflict 所有可能时刻都有效，但存在不同读数。其余返回 observed，带上唯一读数和
覆盖所有可能性的最紧年龄闭区间 (最小年龄, 最大年龄)。

提示：类比 Go 缓存的 TTL。先判断证据还能用多久，再决定能否采信值。
复盘：即使观测年龄为零，为什么也要区分“最近观测”和“持续保持”？
"""

from .freshness import Decision, Observation

HOOK = "freshness_decision"


def solve(rows: tuple[Observation, ...], now: int, limit: int) -> Decision:
    raise NotImplementedError("TODO LAB-180")


def check():
    a = Observation("cache", "100%", 96, 96)
    b = Observation("probe", "40%", 96, 99)
    c = Observation("mirror", "100%", 96, 99)
    assert solve((), 110, 10) == Decision("missing")
    assert solve((a, b), 110, 10) == Decision("expired")
    assert solve((a, b), 110, 11) == Decision("uncertain")
    assert solve((b, a), 110, 14) == Decision("conflict")
    assert solve((a, c), 110, 14) == Decision("observed", "100%", (11, 14))
    assert solve((c, a), 110, 13) == Decision("uncertain")
    assert solve((a,), 96, 0) == Decision("observed", "100%", (0, 0))
