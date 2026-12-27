"""LAB-207 预测区间随时间推移，何时需要关注？

span 是 206 在 sampled 时刻给出的相对分钟范围。now 是本次评估时间。
没有预测（None）、采样在未来或年龄超过 ttl 均返回 unknown。恰好 ttl 仍可用。
其余按以下顺序判断，包含已写满的情况。
urgent  所有可行轨迹都在从现在起 urgent 分钟内或此前写满。
watch   只有部分可能在该期限内写满。
clear   所有轨迹在从现在起 clear 分钟内都不会写满。
buffer  其余情形。两个期限都包含截止分钟，0 <= urgent < clear。
Horizon(None, None) 表示按模型不会写满。仅 latest 为 None 表示存在不写满的可能。

提示：类比 Go context 的绝对 deadline。记得比较采样时钟和评估时钟。
复盘：为什么无法预测与预测不会写满要分开处理？
"""

from .disk_alarm import Limits
from .disk_horizon import Horizon

HOOK = "disk_risk"


def solve(span: Horizon | None, sampled: int, now: int, limits: Limits) -> str:
    raise NotImplementedError("TODO LAB-207")


def check():
    limits = Limits(3, 7, 2)
    assert solve(None, 10, 10, limits) == "unknown"
    assert solve(Horizon(None, None), 10, 10, limits) == "clear"
    assert solve(Horizon(0, 0), 10, 9, limits) == "unknown"
    assert solve(Horizon(0, 0), 10, 13, limits) == "unknown"
    assert solve(Horizon(0, 5), 10, 12, limits) == "urgent"
    assert solve(Horizon(0, None), 10, 10, limits) == "watch"
    assert solve(Horizon(5, 6), 10, 12, limits) == "watch"
    assert solve(Horizon(9, None), 10, 12, limits) == "buffer"
    assert solve(Horizon(10, None), 10, 12, limits) == "clear"
