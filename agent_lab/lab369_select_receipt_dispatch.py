"""LAB-369 确认登记后，哪些请求仍值得交给发送器？

status 是 LAB-368 对本批的核对结果。只有 committed 才筛选，其余一律返回
空元组。batch 按原登记顺序给出。state 是同次回读的可信状态，已核对页的
重叠内容一致。now 是非负虚拟秒。attempted 是本任务已尝试发送的编号集合，
含结果未知的调用。调用方保证单个发送者串行处理，本题只筛选，不实际发送。

按 batch 原序返回符合全部条件的 PageRequest 元组。请求必须属于当前快照、
编号仍在 active、now 严格小于 expires、编号不在 attempted，且租约的半开
区间至少有一个位置还没有收到。页从 offset 开始覆盖 len(items) 个位置。
判断覆盖时要合并乱序、相邻或重叠页，忽略空页。不能逐位置遍历巨大缺口。

部分覆盖仍交出完整原请求，不更改编号、租期或区间。不要夹带其他批次的
请求，不修改状态或退回额度。即使结果为空，也不能据此判断所有页已收齐。

提示：类比 Go 中准备好 RPC 后，排队期间缓存被其他协程填充。
复盘：为什么同一个请求编号不能拿来发送裁短后的区间？
"""

from dataclasses import replace

from .report_receipts import (DeliveryAttempt, DeliveryReceipt, PageLease, PageRequest,
                              PageState, ReceiptPage)

HOOK = "select_receipt_dispatch"


def solve(status: str, batch: tuple[PageRequest, ...], state: PageState,
          now: int, attempted: frozenset[str]) -> tuple[PageRequest, ...]:
    raise NotImplementedError("TODO LAB-369")


def check():
    item = DeliveryReceipt(DeliveryAttempt("a", "g", "t", 1, "d"), "pending")
    a, b, c, d, e = tuple(PageRequest(name, PageLease("s", i, i + 4, 10))
                          for name, i in zip("abcde", range(0, 20, 4)))
    batch = (a, b, c, d)
    pages = (ReceiptPage("s", 2, (item,) * 3), ReceiptPage("s", 0, (item,) * 2),
             ReceiptPage("s", 4, (item,) * 2), ReceiptPage("s", 7, (item,)),
             ReceiptPage("s", 6, ()), ReceiptPage("s", 4, (item,) * 2))
    state = PageState("s", (*batch, e), ("e", "d", "c", "b", "a"), pages)
    tried = frozenset({"c"})
    assert solve("committed", batch, state, 9, tried) == (b, d)
    assert solve("committed", batch, replace(state, active=("d",)), 9, tried) == (d,)
    assert solve("committed", batch, state, 10, tried) == ()
    for status in ("pending", "review", "superseded", "unknown"):
        assert solve(status, batch, state, 9, tried) == ()
    newer = replace(state, snapshot="v", pages=())
    assert solve("committed", batch, newer, 9, tried) == ()
    huge = PageRequest("x", PageLease("s", 0, 10**12, 11))
    sparse = PageState("s", (huge,), ("x",), pages)
    assert solve("committed", (huge,), sparse, 10, frozenset()) == (huge,)
    overlap = (ReceiptPage("s", 0, (item,) * 3), ReceiptPage("s", 1, (item,) * 3))
    assert solve("committed", batch, replace(state, pages=overlap), 9, tried) == (b, d)
