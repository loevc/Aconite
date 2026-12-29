"""LAB-364 已过期的补查请求返回短页，接手者的租约还能保留吗？

state 是单个投递任务的不可变状态。issued 留存发出过的请求（包括过期和旧
快照），request_id 唯一且不复用。active 按发出顺序列出仍在途的请求编号。
pages 只含同一快照内已经核对过的页，重叠处一致。旧状态可信。

未知编号或编号对应旧快照时，直接返回原状态。当前快照内的已知请求即使
不在 active 中也要核对证据。要求 page.snapshot 匹配，offset 是整数且等于
该租约的 start（排除 bool），items 长度不得超过 stop-start。可空或提前结束。
将每个重叠位置的 DeliveryReceipt 完整比较。任何不符都抛 ValueError，
不返回部分更新。只比较同一位置，不要自行判断不同位置的业务状态。

合法响应仅移除 active 中与 request_id 相同的编号，保留其他编号及原序。
即使收到空页或全重复页也要结束该请求。若至少补入一个新位置，将整页
追加到 pages 末尾，否则保留原 pages。返回新的 PageState 或不变的原值。
不修改 snapshot 或 issued，不发布新请求，不按最大偏移量分配空间。

提示：类比 Go 并行 RPC，区分负责一次调用的编号和调用覆盖的数据范围。
复盘：若只按区间或起点删除租约，旧响应会对下一次补查造成什么影响？
"""

from dataclasses import replace

from .report_receipts import DeliveryAttempt, DeliveryReceipt, PageLease, PageRequest, PageState, ReceiptPage

HOOK = "accept_receipt_page"


def solve(state: PageState, request_id: str, page: ReceiptPage) -> PageState:
    raise NotImplementedError("TODO LAB-364")


def check():
    key = DeliveryAttempt("a", "g", "t", 1, "d")
    pending = DeliveryReceipt(key, "pending")
    sent = DeliveryReceipt(key, "sent", "m")
    old = PageRequest("old", PageLease("s", 1, 4, 3))
    new = PageRequest("new", PageLease("s", 1, 4, 7))
    other = PageRequest("prior", PageLease("v", 1, 4, 2))
    left = PageRequest("left", PageLease("s", 0, 1, 9))
    right = PageRequest("right", PageLease("s", 4, 5, 9))
    head = ReceiptPage("s", 0, (sent, pending))
    state = PageState("s", (left, old, new, other, right), ("left", "new", "right"), (head,))
    page = ReceiptPage("s", 1, (pending, sent))
    closed = replace(state, active=("left", "right"))
    for ignored in ("prior", "unknown"):
        assert solve(state, ignored, replace(page, offset=-1)) == state
    late = replace(state, pages=(head, page))
    assert solve(state, "old", page) == late
    assert solve(late, "old", page) == late
    assert solve(late, "new", page) == replace(late, active=closed.active)
    assert solve(state, "new", replace(page, items=())) == closed
    assert solve(state, "new", replace(page, items=(pending,))) == closed
    full = replace(page, items=(pending, sent, pending))
    assert solve(late, "new", full) == replace(closed, pages=(head, page, full))
    for invalid in (replace(page, snapshot="v"), replace(page, offset=0), replace(page, offset=True),
                    replace(page, offset=1.0), replace(page, items=(pending, sent, sent, sent)),
                    replace(page, items=(sent,)), replace(page, items=(pending, pending, sent))):
        for request_id in ("old", "new"):
            try:
                solve(late, request_id, invalid)
            except ValueError:
                continue
            raise AssertionError("拒绝错配、越界或覆盖已有证据的响应")
