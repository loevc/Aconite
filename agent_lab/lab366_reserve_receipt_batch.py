"""LAB-366 分页一直返回空页，如何限制整个任务的查询成本？

输入是同一时刻的可信 PageState 和 LAB-365 决策。now 是非负虚拟秒，
ttl 是正整数秒，limit 是非负整数，三者均排除 bool，非法抛 ValueError。
执行一次纯状态转换，不发 RPC。issued 是整个任务的唯一计费记录，
包括旧快照、已过期和已返回的请求。即使上限下调也不要删除历史。

wait 和 complete 原样保留 action、wake_at 和 state，即使额度用完。
fetch 时按剩余额度截取 ranges 前缀。没有额度就返回 ScanBatch("exhausted", state)。
否则依次使用 ids 前缀配对，生成当前快照的 PageRequest，租约在 now + ttl
到期。将这批请求追加到 issued，编号追加到 active。保留旧数据和顺序。
返回 action="fetch"、新状态和仅本轮新增的 requests。未用字段取默认值。

ids 是字符串元组。只检查实际要用的编号，数量不足、空白、首尾有空格或
其他空白字符、批内重复或复用任何历史编号时整批抛 ValueError。
不要因编号不足擅自缩小本批。未用的编号不校验。

提示：类比 Java 里的事务性发件箱，区分计划、登记与发送三个时刻。
复盘：若只统计 active，快速返回的空页会怎样影响总调用次数？
"""

from dataclasses import replace

from .report_receipts import (DeliveryAttempt, DeliveryReceipt, PageLease, PageRequest,
                              PageState, ReceiptPage, ScanBatch, ScanDecision)

HOOK = "reserve_receipt_batch"


def solve(state: PageState, decision: ScanDecision, now: int, ttl: int,
          limit: int, ids: tuple[str, ...]) -> ScanBatch:
    raise NotImplementedError("TODO LAB-366")


def check():
    prior = PageRequest("old", PageLease("v", 0, 2, 4))
    live = PageRequest("live", PageLease("s", 2, 4, 9))
    item = DeliveryReceipt(DeliveryAttempt("a", "g", "t", 1, "d"), "pending")
    state = PageState("s", (prior, live), ("live",), (ReceiptPage("s", 7, (item,)),))
    waiting = replace(state, pages=(ReceiptPage("s", 0, (item, item)),))
    full = replace(state, pages=(ReceiptPage("s", 0, (item,) * 4),))
    fetch = ScanDecision("fetch", ranges=((0, 2), (4, 6), (6, 7)))
    a = PageRequest("a", PageLease("s", 0, 2, 8))
    b = PageRequest("b", PageLease("s", 4, 6, 8))
    updated = replace(state, issued=(prior, live, a, b), active=("live", "a", "b"))
    for ids in (("a", "b"), ("a", "b", "old")):
        assert solve(state, fetch, 5, 3, 4, ids) == ScanBatch("fetch", updated, (a, b))
    for limit in (0, 2):
        assert solve(state, fetch, 5, 3, limit, ()) == ScanBatch("exhausted", state)
        assert solve(waiting, ScanDecision("wait", 9), 5, 3, limit, ()) == ScanBatch("wait", waiting, wake_at=9)
        assert solve(full, ScanDecision("complete"), 5, 3, limit, ()) == ScanBatch("complete", full)
    invalid = [(5, 3, 4, ids) for ids in (("a",), ("a", "a"), ("a", "old"), ("live", "b"),
                                         ("", "b"), ("a", " b"), ("a", "b\t"), ("a", " "))]
    for index, minimum in enumerate((0, 1, 0)):
        for value in (minimum - 1, True, 3.0):
            args = [5, 3, 4, ("a", "b", "c")]
            args[index] = value
            invalid.append(tuple(args))
    for args in invalid:
        try:
            solve(state, fetch, *args)
        except ValueError:
            continue
        raise AssertionError(f"应整批拒绝 {args!r}")
