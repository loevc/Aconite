"""LAB-38 · 让重投避开租约占用，并受总截止时刻约束。

输入均为整数虚拟时间。attempt 为已尝试次数，从 1 开始，至多允许 5 次投递。
只对 timeout 和 stale 两类原因安排重试。第 1 次失败后等待 2，之后每次翻倍，
等待上限为 10。最早重投时间既要满足从 now 起的等待，也不能早于当前租约 expires。
如果达到次数上限、遇到其他原因、或最早时刻已经达到或超过 deadline，返回 None。
否则返回最早重投的绝对时刻。输入时间均非负。不要实际 sleep。
提示　区分相对退避时长和绝对截止时刻。两项等待可以重叠。
复盘　若大量工单同时失败，固定退避会有什么问题？可以怎样引入可复现的抖动？
"""

HOOK = "backoff"


def solve(reason: str, attempt: int, now: int, expires: int, deadline: int) -> int | None:
    raise NotImplementedError("TODO LAB-38")


def check():
    assert solve("timeout", 1, 10, 15, 20) == 15, "等待租约结束"
    assert solve("stale", 2, 16, 20, 21) == 20, "可以在到期瞬间接管"
    assert solve("timeout", 3, 20, 21, 29) == 28, "指数退避"
    assert solve("timeout", 4, 20, 15, 31) == 30, "退避封顶"
    assert solve("stale", 2, 16, 20, 20) is None, "截止时刻不可投递"
    assert solve("timeout", 1, 0, 31, 30) is None, "租约晚于截止时间"
    assert solve("timeout", 5, 10, 10, 99) is None, "次数用完"
    for reason in ("conflict", "denied", "unknown"):
        assert solve(reason, 1, 0, 0, 30) is None, reason
