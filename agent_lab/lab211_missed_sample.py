"""LAB-211 采集器没有返回，如何避免空转和重复告警？

failures 为此前连续采样失败次数，非负整数。现在又失败一次，返回 Step。
保留磁盘告警是否激活和最近采样时间，恢复确认归零。失败累计次数加一，不封顶。
按本次在内的失败次数，首次等 1 分钟、第二次等 2 分钟、第三次等 4 分钟，
第四次及之后等 8 分钟。wake 为动作 sample 和绝对时间。恰好第三次发出一次
采集异常事件 degraded，其余为 none。不能构造随失败次数增大的超大整数。

提示：类比 Java 定时任务的有上限退避，区分计数器与计时器。
复盘：为什么采集异常和磁盘写满不能用同一个布尔标记表示？
"""

from .disk_alarm import Alarm, Wake
from .patrol import Step

HOOK = "missed_sample"


def solve(alarm: Alarm, failures: int, now: int) -> Step:
    raise NotImplementedError("TODO LAB-211")


def check():
    alarm = Alarm(True, 1, 12)
    kept = Alarm(True, 0, 12)
    assert solve(alarm, 0, 15) == Step(kept, 1, Wake(16, "sample"), "none")
    assert solve(kept, 1, 16) == Step(kept, 2, Wake(18, "sample"), "none")
    assert solve(kept, 2, 18) == Step(kept, 3, Wake(22, "sample"), "degraded")
    assert solve(kept, 3, 22) == Step(kept, 4, Wake(30, "sample"), "none")
    assert solve(Alarm(), 2, 0) == Step(Alarm(), 3, Wake(4, "sample"), "degraded")
    assert solve(Alarm(), 10000, 5) == Step(Alarm(), 10001, Wake(13, "sample"), "none")
