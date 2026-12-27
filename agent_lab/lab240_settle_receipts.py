"""LAB-240 到截止时间后，如何为每次调用结算一个结果？

calls 按发出顺序排列，编号唯一。records 顺序不定，时间和 deadline 均为非负整数。
只接收 batch 相符、Call 完全一致（含服务与工具）、at <= deadline 的回执。
同一调用没有有效回执时记 timeout。只有一种正文时记 ok 并保留原文（允许空串），
不同时刻的相同正文也算重复。两种及以上正文记 conflict。仅 ok 可以带正文。
按 calls 顺序返回 Outcome 元组，输入只读。目标复杂度为调用数与回执数之和。

提示：类比 Go map 聚合请求结果，注意一个调用首次冲突后又收到相同副本的情况。
复盘：上一轮也有 r2，用本轮编号查表为什么仍可能拿到旧日志？
"""

from .model_events import Call, WORKER
from .tool_receipts import BATCH, CALLS, CLASH, FAST, LATE, OLD, SLOW, Outcome, Receipt

HOOK = "settle_receipts"


def solve(batch: str, calls: tuple[Call, ...], records: tuple[Receipt, ...], deadline: int) -> tuple[Outcome, ...]:
    raise NotImplementedError("TODO LAB-240")


def check():
    log = Outcome("r2", "ok", SLOW.text)
    status = Outcome("r1", "ok", FAST.text)
    wrong = Receipt(BATCH, Call("r1", WORKER), 2, "other")
    duplicate = Receipt(BATCH, SLOW.call, 2, SLOW.text)
    assert solve(BATCH, (), (SLOW,), 10) == ()
    assert solve(BATCH, CALLS, (FAST, OLD, SLOW, wrong, duplicate, LATE), 10) == (log, status)
    assert solve(BATCH, CALLS, (OLD, FAST, LATE), 10) == (Outcome("r2", "timeout"), status)
    assert solve(BATCH, CALLS, (SLOW, CLASH, SLOW), 10) == (
        Outcome("r2", "conflict"), Outcome("r1", "timeout"))
    empty = Receipt("other", FAST.call, 0, "")
    assert solve("other", (FAST.call,), (empty,), 0) == (Outcome("r1", "ok", ""),)
