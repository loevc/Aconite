"""LAB-362 并行读取回执时，乱序返回的重叠分页是否已经覆盖完整快照？

attempt、snapshot 和 total 来自可信任务清单。total 仍须校验为非负整数，
排除 bool，非法抛 ValueError。页按到达顺序给出，先忽略其他快照的所有页。
每页从零基 offset 起连续存放 items，允许空页。offset 必须是 0 到 total 的
整数，排除 bool，任何内容都不能超出范围。目标快照页越界或同一位置出现
不同内容，直接返回 DeliveryResolution("review")，优先于缺页和业务裁决。

检查全部目标页后，缺少任一位置就返回 DeliveryResolution("wait")。
上述两种情况都不能调用 resolve。仅当全部位置一致且齐全时，按位置升序
组装 tuple，调用一次 LAB-361 的 resolve(attempt, items)，返回其结果，异常
原样上抛。total=0 的完整空快照也要裁决。同位置重复只保留一份，不同位置
内容相同仍保留。不要自行过滤其他投递尝试的回执，它们也占快照位置。

内存应随实际收到的不同位置数量增长，不能按 total 预分配或逐个扫描缺口。
提示：类比 Go 并行分段下载，区分字节总和与已覆盖的偏移量个数。
复盘：即使中途已覆盖所有位置，为什么还要核对随后到达的重传页？
"""

from collections.abc import Callable
from dataclasses import replace
from itertools import permutations
from unittest.mock import Mock

from .report_receipts import DeliveryAttempt, DeliveryReceipt, DeliveryResolution, ReceiptPage

HOOK = "assemble_receipts"
Resolve = Callable[[DeliveryAttempt, tuple[DeliveryReceipt, ...]], DeliveryResolution]


def solve(attempt: DeliveryAttempt, snapshot: str, total: int,
          pages: tuple[ReceiptPage, ...], resolve: Resolve) -> DeliveryResolution:
    raise NotImplementedError("TODO LAB-362")


def check():
    key = DeliveryAttempt("a", "room", "id", 1, "draft")
    sent = DeliveryReceipt(key, "sent", "m")
    other = DeliveryReceipt(replace(key, room="else"), "pending")
    head = ReceiptPage("v", 0, (sent, other))
    tail = ReceiptPage("v", 1, (other, sent))
    empty = ReceiptPage("v", 3, ())
    old = ReceiptPage("old", -1, (other,))
    unused = Mock()
    for bad in (-1, True, 1.0):
        try:
            solve(key, "v", bad, (), unused)
        except ValueError:
            pass
        else:
            raise AssertionError("校验总数")
    for total in (3, 100_000):
        assert solve(key, "v", total, (head, head, old), unused) == DeliveryResolution("wait")
    for page in (replace(empty, offset=4), replace(head, offset=2), replace(head, offset=-1),
                 replace(head, offset=False), replace(head, offset=0.0), ReceiptPage("v", 1, (sent,))):
        assert solve(key, "v", 3, (head, tail, page), unused) == DeliveryResolution("review")
    assert solve(key, "v", 5, (head, ReceiptPage("v", 0, (other,))), unused) == DeliveryResolution("review")
    unused.assert_not_called()
    answer = DeliveryResolution("sent", "m")
    for order in permutations((head, tail, empty)):
        callback = Mock(return_value=answer)
        assert solve(key, "v", 3, (*order, old, head), callback) == answer
        callback.assert_called_once_with(key, (sent, other, sent))
    callback = Mock(return_value=DeliveryResolution("wait"))
    assert solve(key, "v", 0, (old,), callback) == DeliveryResolution("wait")
    callback.assert_called_once_with(key, ())
    failure = TimeoutError("裁决超时")
    try:
        solve(key, "v", 3, (head, tail), Mock(side_effect=failure))
    except TimeoutError as exc:
        assert exc is failure
    else:
        raise AssertionError("不得吞掉裁决异常")
