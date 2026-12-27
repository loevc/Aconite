"""LAB-209 什么时候醒来，醒来后需要新读数吗？

level 是 207 此刻的分级，state 是 208 刚更新的状态。无迟到记录，输入一致。
返回 Wake(绝对分钟, 动作)，从以下规则选最早时间，同分钟优先 sample。
1. unknown 立即 sample。其余情况最迟在预测首次过期的分钟 sample。
2. 激活且已确认恢复一次，1 分钟后 sample。其他激活情况或 watch，2 分钟后 sample。
3. 若预测仍有效，只靠时间流逝就能使当前分级变化，则在第一次变化时 review。
   review 复用原采样，不能把它算成新的恢复证据。过期必须 sample。
全部时间均为整数分钟，不得逐分钟扫描。只给出下一步，不调用工具。

提示：类比 Go 的定时器，列出每个条件可能第一次成立的绝对时刻。
复盘：如果最早写满时间刚好落在解除观察期限上，clear 还能维持吗？
"""

from .disk_alarm import Alarm, Limits, Wake
from .disk_horizon import Horizon

HOOK = "next_review"


def solve(span: Horizon | None, sampled: int, now: int, limits: Limits,
          level: str, state: Alarm) -> Wake:
    raise NotImplementedError("TODO LAB-209")


def check():
    limits = Limits(3, 7, 10)
    idle = Alarm(False, 0, 10)
    active = Alarm(True, 0, 10)
    assert solve(None, 10, 12, limits, "unknown", idle) == Wake(12, "sample")
    assert solve(Horizon(12, None), 10, 11, limits, "clear", idle) == Wake(15, "review")
    assert solve(Horizon(7, 10), 10, 12, limits, "buffer", idle) == Wake(14, "review")
    assert solve(Horizon(3, 6), 10, 12, limits, "watch", idle) == Wake(13, "review")
    assert solve(Horizon(3, 7), 10, 12, limits, "watch", idle) == Wake(14, "sample")
    assert solve(Horizon(2, 3), 10, 12, limits, "urgent", active) == Wake(14, "sample")
    assert solve(Horizon(None, None), 10, 12, limits, "clear", Alarm(True, 1, 10)) == Wake(13, "sample")
    assert solve(Horizon(None, None), 10, 12, limits, "clear", idle) == Wake(21, "sample")
    assert solve(Horizon(18, 25), 10, 12, limits, "clear", idle) == Wake(21, "sample")
    assert solve(Horizon(1, None), 10, 20, limits, "watch", idle) == Wake(21, "sample")
