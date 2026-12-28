"""LAB-268 撤销响应丢失后，Agent 能向用户确认什么？

receipts 是同一会话可信的尝试回执，可能乱序或重复。每次重试沿用请求号，
plan 是完整预览的唯一标识。忽略其他请求号，即使计划相同。
同号出现不同计划时返回 mismatch，优先于成功。否则只要有 committed 就返回
confirmed，表示至少一次提交成功。只有 stale 时返回 stale，仅描述已知尝试。
找不到该请求的记录返回 unknown。同号记录中出现未知状态一律抛 ValueError。
调用方只生成提示，不自动重试。

提示：类比 Java 消息消费者，把业务请求与每次投递分开，先考虑乱序情况下的证据。
复盘：为什么当前值和目标一致仍不能证明这次请求成功？为什么成功也不能证明当前值？
"""

from .preferences import UndoReceipt

HOOK = "undo_outcome"


def solve(request: str, plan: str, receipts: tuple[UndoReceipt, ...]) -> str:
    raise NotImplementedError("TODO LAB-268")


def check():
    ok = UndoReceipt("x", "a", "committed")
    old = UndoReceipt("x", "a", "stale")
    other = UndoReceipt("y", "a", "committed")
    reused = UndoReceipt("x", "b", "stale")
    assert solve("x", "a", ()) == "unknown"
    assert solve("x", "a", (other,)) == "unknown"
    assert solve("x", "a", (old, other, old)) == "stale"
    assert solve("x", "a", (old, ok, ok)) == "confirmed"
    assert solve("x", "a", (ok, old)) == "confirmed"
    assert solve("x", "a", (ok, reused)) == "mismatch"
    assert solve("x", "a", (reused, ok)) == "mismatch"
    bad = UndoReceipt("x", "a", "pending")
    assert solve("y", "a", (bad, other)) == "confirmed"
    try:
        solve("x", "a", (ok, reused, bad))
    except ValueError:
        return
    raise AssertionError("不能忽略同号回执中的未知状态")
