"""LAB-365 如果一直没有响应，Agent 最早何时值得醒来？

state 已核验，active 只含当前快照的已知编号，可能尚未清除过期租约。
total、now 非负，width、budget 均为正整数。返回 ScanDecision，不修改状态。
只通过 LAB-363 的纯函数 plan(snapshot, total, pages, leases, t, width, budget)
探测缺口。leases 按 issued 顺序取所有 active 请求的租约，过期也照传。
除虚拟秒 t 外各次调用参数相同。异常原样传播。

先探测 now。有区间则返回 action="fetch"，ranges 原样保留整批区间。
若当前无缺口，假设之后不再收到响应，找出首次能查到缺口的未来秒数，
返回 action="wait"，wake_at 填该绝对秒数，不能提前预约具体区间。
永远不会再有缺口时返回 action="complete"，只表示分页收齐。未用字段取默认值。
只能探测 now 和 active 的未来到期时刻，同一时刻最多一次。不能逐秒轮询。

提示：类比 Go 的 time.Timer。多个租约可覆盖同一位置，失去一份覆盖
未必使该位置可查。进阶挑战是用对数次探测找到首次可查时刻。
复盘：若在定时器触发前收到短页，为什么需要重新调度？
"""

from collections.abc import Callable
from unittest.mock import Mock

from .report_receipts import (DeliveryAttempt, DeliveryReceipt, PageLease, PageRequest,
                              PageState, ReceiptPage, ScanDecision)

HOOK = "schedule_receipt_scan"


def solve(state: PageState, total: int, now: int, width: int, budget: int,
          plan: Callable) -> ScanDecision:
    raise NotImplementedError("TODO LAB-365")


def check():
    far = 10**12
    issued = tuple(PageRequest(name, PageLease("s", 0, 6, expiry))
                   for name, expiry in (("old", 5), ("a", 7), ("done", 8),
                                        ("b", 7), ("c", far)))
    state = PageState("s", issued, ("c", "a", "b", "old"), ())
    leases = tuple(r.lease for r in issued if r.request_id != "done")
    batch = ((0, 3), (3, 6))
    seen = set()

    def probe(snapshot, total, pages, active, t, width, budget):
        assert (snapshot, total, pages, active, width, budget) == ("s", 6, (), leases, 3, 2)
        assert t in (5, 7, far) and t not in seen
        assert seen or t == 5
        seen.add(t)
        return batch if t == far else ()

    assert solve(state, 6, 5, 3, 2, probe) == ScanDecision("wait", far)
    assert far in seen
    ready = Mock(return_value=batch)
    assert solve(state, 6, far, 3, 2, ready) == ScanDecision("fetch", ranges=batch)
    ready.assert_called_once_with("s", 6, (), leases, far, 3, 2)
    empty = PageState("s", (), (), ())
    assert solve(empty, 0, 5, 3, 2, Mock(return_value=())) == ScanDecision("complete")
    item = DeliveryReceipt(DeliveryAttempt("a", "g", "t", 1, "d"), "pending")
    full = PageState("s", issued, state.active, (ReceiptPage("s", 0, (item,) * 6),))
    covered = Mock(return_value=())
    assert solve(full, 6, 5, 3, 2, covered) == ScanDecision("complete")
    assert covered.call_args_list[0].args[2] == full.pages
    early = PageRequest("x", PageLease("s", 0, 3, 7))
    later = PageRequest("y", PageLease("s", 3, 6, 12))
    split = PageState("s", (later, early), ("y", "x"), ())

    def separate(snapshot, total, pages, active, t, width, budget):
        assert t in (5, 7, 12)
        return {5: (), 7: batch[:1], 12: batch}[t]

    assert solve(split, 6, 5, 3, 2, separate) == ScanDecision("wait", 7)
    error = RuntimeError("探测失败")
    try:
        solve(state, 6, 5, 3, 2, Mock(side_effect=error))
    except RuntimeError as exc:
        assert exc is error
    else:
        raise AssertionError("探测失败不能视为收齐")
