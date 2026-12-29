"""LAB-363 回执缺页时，哪些区间值得消耗本轮的查询名额？

只制定计划。total 是快照总位置数，now 为虚拟秒，budget 为本轮最多查询次数，
三者均为非负整数。width 是单次最多读取的条数，正整数。均排除 bool。
先忽略其他快照的所有页和租约，再检查目标快照的全部元数据，预算为零也要检查。
非法抛 ValueError。页内容的一致性由 LAB-362 负责，本题只读区间。

ReceiptPage 从 offset 开始覆盖 len(items) 个位置，允许空页。offset 是非负整数，
结束位置不得超过 total。PageLease 的 start、stop、expires 均为非负整数，
0 <= start < stop <= total。以上整数均排除 bool。只有 now < expires 时
该半开区间仍在途。租约即使到期也要校验。已收到的页始终有效。

按位置从小到大补查，跳过已收到或仍在途的位置。每次从最早缺口开始，
在不跨越已覆盖位置的前提下尽量取满 width，直到次数耗尽或没有缺口。
返回由 (start, stop) 半开区间组成的 tuple。空结果也可能表示正在等待在途页。
不可按 total 分配空间或逐位置扫描，工作量应取决于输入区间数和实际返回数。

提示：类比 Go 服务的并行分段读取。画出重叠、嵌套和相邻区间，观察右边界。
复盘：过期请求的响应晚到，为什么仍要核对同一位置是否出现互相矛盾的回执？
"""

from dataclasses import replace

from .report_receipts import DeliveryAttempt, DeliveryReceipt, PageLease, ReceiptPage

HOOK = "plan_receipt_gaps"
Ranges = tuple[tuple[int, int], ...]


def solve(snapshot: str, total: int, pages: tuple[ReceiptPage, ...], leases: tuple[PageLease, ...],
          now: int, width: int, budget: int) -> Ranges:
    raise NotImplementedError("TODO LAB-363")


def check():
    item = DeliveryReceipt(DeliveryAttempt("a", "r", "t", 1, "d"), "pending")
    page = ReceiptPage("v", 4, (item,) * 3)
    other = ReceiptPage("old", -1, (item,))
    lease = PageLease("v", 2, 5, 8)
    leases = (PageLease("v", 7, 9, 10), lease, PageLease("v", 3, 4, 20),
              PageLease("old", -1, 99, 20))
    pages = (page, other, page, ReceiptPage("v", 12, ()))
    assert solve("v", 12, pages, leases, 7, 2, 4) == ((0, 2), (9, 11), (11, 12))
    assert solve("v", 12, pages, leases, 8, 4, 2) == ((0, 3), (9, 12))
    assert solve("v", 12, pages, leases, 10, 3, 2) == ((0, 3), (7, 10))
    assert solve("v", 0, (), (), 0, 1, 1) == ()
    assert solve("v", 8, (), (), 0, 3, 0) == ()
    assert solve("v", 8, (), (), 0, 3, 3) == ((0, 3), (3, 6), (6, 8))
    assert solve("v", 8, (), (PageLease("v", 0, 8, 1),), 0, 1, 8) == ()
    assert solve("v", 100_000, (), (PageLease("v", 0, 99_999, 1),), 0, 3, 1) == ((99_999, 100_000),)

    def invalid(total=12, received=(), active=(), now=10, width=3, budget=0):
        try:
            solve("v", total, received, active, now, width, budget)
        except ValueError:
            return
        raise AssertionError("即使没有查询名额也要校验元数据")

    invalid(width=0)
    invalid(received=(page, replace(page, offset=10)))
    invalid(active=(replace(lease, stop=2),))
    invalid(active=(replace(lease, stop=13),))
    for bad in (-1, True, 1.5):
        invalid(total=bad)
        invalid(now=bad)
        invalid(width=bad)
        invalid(budget=bad)
        invalid(received=(replace(page, offset=bad),))
        for field in ("start", "stop", "expires"):
            invalid(active=(replace(lease, **{field: bad}),))
