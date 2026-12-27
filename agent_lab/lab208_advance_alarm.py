"""LAB-208 防止同一份采样重复开关告警。

返回 (新 Alarm, 事件字符串)。初始 Alarm()。输入状态合法，等级来自 207。
1. sampled 早于 last_sample 则整条忽略，返回原状态和 none。
2. 其余情况把 last_sample 更新为 sampled。urgent 立即激活，清空确认数，
   仅从未激活转为激活时发 open。同一采样复评也可能升级。
3. clear 只在激活时累计，必须是比上次更新的采样。第一次记 1，第二次解除，
   清零并发 resolve。同一采样重复 clear 保持计数。未激活时计数为零。
4. watch、buffer、unknown 保持激活状态并清零确认数。其余未指定事件一律 none。

提示：类比 Go 消费者的事件时间水位，区分迟到、重复和同一数据的新判定。
复盘：如果用评估时间代替采样时间计数，定时巡检会引入什么错误？
"""

from .disk_alarm import Alarm

HOOK = "advance_alarm"


def solve(state: Alarm, sampled: int, level: str) -> tuple[Alarm, str]:
    raise NotImplementedError("TODO LAB-208")


def check():
    active = Alarm(True, 0, 0)
    first = Alarm(True, 1, 1)
    assert solve(Alarm(), 0, "urgent") == (active, "open")
    assert solve(Alarm(False, 0, 0), 0, "urgent") == (active, "open")
    assert solve(active, 0, "urgent") == (active, "none")
    assert solve(active, 1, "clear") == (first, "none")
    assert solve(first, 1, "clear") == (first, "none")
    assert solve(first, 0, "urgent") == (first, "none")
    assert solve(first, 2, "clear") == (Alarm(False, 0, 2), "resolve")
    assert solve(Alarm(), 1, "clear") == (Alarm(False, 0, 1), "none")
    for level in ("watch", "buffer", "unknown", "urgent"):
        assert solve(first, 2, level) == (Alarm(True, 0, 2), "none")
