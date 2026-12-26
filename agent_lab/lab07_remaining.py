"""LAB-07 · 恢复时不要重置预算。

返回还能执行的决策步数。原始总上限和恢复时的新总上限都有效，不能因重启扩容。
新上限小于已用步数时返回零。快照的已用步数超过原上限时抛 ValueError。
三个计数均要求非负 int，布尔值或其他类型也抛 ValueError。事件和尝试来自可信快照。
提示　类比消息重投，先分清生命周期总额度和本次可用额度。
复盘　用成功的事件数代替已用步数，会给频繁超时的任务带来什么好处？
"""

from .runtime import Checkpoint, Event

HOOK = "remaining"


def solve(snapshot: Checkpoint, new_limit: int) -> int:
    raise NotImplementedError("TODO LAB-07")


def check():
    snapshot = Checkpoint((Event("status", "stopped"),), ("status", "logs"), 2, 5)
    for limit, expected in [(6, 3), (4, 2), (2, 0), (1, 0), (0, 0)]:
        actual = solve(snapshot, limit)
        assert type(actual) is int and actual == expected, (limit, actual)
    assert solve(Checkpoint((), (), 0, 7), 3) == 3, "没有消耗"
    for used, original, new in [(3, 2, 5), (-1, 2, 3), (0, -1, 2), (0, 2, -1),
                                (True, 2, 3), (0, False, 3), (0, 2, True), (0, 2, 1.0)]:
        try:
            solve(Checkpoint((), (), used, original), new)
        except ValueError:
            continue
        raise AssertionError((used, original, new))
