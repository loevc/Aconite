"""LAB-524 两份复核轨迹相差一步，能认定漏掉了哪次观察吗？

left 和 right 是两条记录的有序事件元组，同名事件可以连续重复。
假设较短的一方仅漏记了一次事件，其他内容与顺序完全相同。找出
从长轨迹删除一个事件后恰好得到短轨迹的所有位置。无需完成 LAB-523。

若假设成立，返回 (较短方, 最早下标, 最晚下标)。较短方用 "left"
或 "right" 表示。下标从 0 开始，指向长轨迹，区间两端都包含。
区间内每个位置都必须可行。若长度差不为一或没有可行位置，返回
None。即便位置唯一，也不能仅凭轨迹断定实际执行时跳过了该步骤。

要求线性时间、常数额外空间，避免循环内切片。提示　类比 Go 中
从两端比较两个切片。删除位置前后分别需要匹配多少个事件？
复盘　为什么两个可行位置之间的事件必然相同？
"""

HOOK = "locate_receipt_omission"


def solve(left: tuple[str, ...], right: tuple[str, ...]) -> tuple[str, int, int] | None:
    raise NotImplementedError("TODO LAB-524")


def check():
    assert solve((), ()) is None
    assert solve((), ("读",)) == ("left", 0, 0)
    assert solve(("读", "判"), ()) is None
    assert solve(("读",), ("判",)) is None
    assert solve(("读", "判"), ("读", "判")) is None
    assert solve(("读", "判"), ("查", "判", "存")) is None
    assert solve(("读", "判"), ("查", "读", "判")) == ("left", 0, 0)
    assert solve(("读", "判", "存"), ("读", "判")) == ("right", 2, 2)
    assert solve(("读", "判", "读"), ("读", "读")) == ("right", 1, 1)
    short = ("查", "读", "读", "判")
    long = ("查", "读", "读", "读", "判")
    assert solve(short, long) == ("left", 1, 3)
    assert solve(long, short) == ("right", 1, 3)
    assert solve(("读",) * 30000, ("读",) * 29999) == ("right", 0, 29999)
