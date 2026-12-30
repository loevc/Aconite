"""LAB-499 如果少了一批诊断，原榜首还会排第一吗？

leader 为已核对的全区间榜首 (编号, 代次, 净额)。details 是该区间
全部已核对的乱序明细 (批号, 编号, 代次, 实际成本, 基线成本)，
只能读取一次，每批每块每代至多一行。无需完成 LAB-498。

每次只排除一个批次，其余批次保持不变。按 (编号, 代次) 累加实际
减基线，只看正净额，按净额降序、编号升序、代次升序取第一名。
返回所有榜首身份发生变化的 (排除批号, 新榜首) 组成的元组，按批号
升序。新榜首格式同 leader，无正净额时用 None。原榜首仅金额变化
不算换人。没有明细的空批不会影响结果。

不能为每批重扫全部块。设明细数为 n，目标时间 O(n log n)，空间
O(n)。提示　类比 Java 服务的稀疏统计表。去掉一批后，哪些块的
总额会变化？沿原排名找到第一个不受影响的块，需要跳过多少项？
复盘　全区间净额为负的块为何也可能成为新榜首？
"""

from collections.abc import Iterable

HOOK = "probe_receipt_leader"
Entry = tuple[int, int, int]
Detail = tuple[int, int, int, int, int]


def solve(leader: Entry, details: Iterable[Detail]) -> tuple[tuple[int, Entry | None], ...]:
    raise NotImplementedError("TODO LAB-499")


def check():
    rows = ((7, 4, 2, 8, 0), (2, 4, 2, 2, 0), (2, 8, 1, 8, 0),
            (7, 8, 1, 0, 9), (2, 6, 1, 5, 0), (7, 6, 1, 1, 0))
    assert solve((4, 2, 10), iter(rows)) == ((7, (8, 1, 8)),)
    assert solve((3, 1, 1), iter(((9, 3, 1, 2, 1),))) == ((9, None),)
    tied = ((10, 4, 3, 5, 0), (11, 4, 3, 5, 0), (12, 4, 2, 5, 0))
    assert solve((4, 3, 10), iter(tied)) == ((10, (4, 2, 5)), (11, (4, 2, 5)))
    stable = ((1, 2, 1, 3, 0), (2, 2, 1, 3, 0), (3, 5, 1, 3, 0))
    assert solve((2, 1, 6), iter(stable)) == ()
    sparse = ((i, i, 1, 1, 0) for i in range(20000))
    assert solve((0, 1, 1), sparse) == ((0, (1, 1, 1)),)
