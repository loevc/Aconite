"""LAB-37 · 接管者能否使用这张回执？

outgoing 是当前代次实际发送的消息。接收端可信，但响应可能延迟、错配或重复。
只有回执明确表示 accept 或 duplicate，且 ticket、version、attempt 与 outgoing 一致，
才能返回 True。回执缺失、其他状态和错配均返回 False。version 与 attempt 必须是
严格的正整数，拒绝布尔值和浮点数。outgoing 已由运行时校验。
提示　LAB-20 按业务键去重。本题要关联的是哪一次请求的响应？
复盘　如果对端只根据工单号去重，不检查正文，duplicate 的含义还可靠吗？
"""

from dataclasses import replace

from .outbox import Receipt
from .team import Delivery

HOOK = "receipt"


def solve(outgoing: Delivery, reply: Receipt | None) -> bool:
    raise NotImplementedError("TODO LAB-37")


def check():
    item = Delivery("ticket", 1, "summary", (3, 2), 2)
    good = Receipt("ticket", 1, 2, "accept")
    assert solve(item, good) is True, "首次接收"
    assert solve(item, replace(good, status="duplicate")) is True, "接收方已确认同一内容"
    assert solve(item, None) is False, "无响应"
    for field, value in (("ticket", "other"), ("version", 2), ("attempt", 1),
                         ("status", "conflict"), ("status", "queued"), ("status", "ACCEPT"),
                         ("version", True), ("attempt", 2.0)):
        assert solve(item, replace(good, **{field: value})) is False, (field, value)
    assert solve(replace(item, attempt=1), replace(good, attempt=True)) is False, "布尔代次"
