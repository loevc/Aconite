"""LAB-04 · 诊断要能指出证据。

按工具取最后一次观察。仅当 status 为 stopped、logs 为 no space、disk 为 100%
时返回「疑似磁盘已满 [i,j,k]」，按上述工具顺序列出从 1 开始的原始位置，无多余空格。
其余情况返回「证据不足」。不要把早期故障当成当前状态。
提示　把观察流看作按工具名更新的物化视图，保留来源位置。
复盘　为什么即使三项齐全，仍只能说疑似？
"""

from .runtime import Event

HOOK = "report"


def solve(history: tuple[Event, ...]) -> str:
    raise NotImplementedError("TODO LAB-04")


def check():
    s = Event("status", "stopped")
    l = Event("logs", "no space")
    d = Event("disk", "100%")
    for history in ((), (s, l), (s, d), (l, d), (s, l, d, Event("disk", "50%")),
                    (s, l, d, Event("status", "running")), (s, l, d, Event("logs", "ok"))):
        assert solve(history) == "证据不足", history
    assert solve((s, l, d)) == "疑似磁盘已满 [1,2,3]", "完整证据"
    assert solve((s, d, s, l)) == "疑似磁盘已满 [3,4,2]", "引用最后一次"
