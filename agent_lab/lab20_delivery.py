"""LAB-20 · 接收方如何处理重复投递？

records 是已接收报告的只读快照。业务键为工单 ticket 和正整数版本 version。
找不到相同键时返回 accept。相同键、相同正文 body 且引用 refs 元组完全一致时返回
duplicate。相同键但内容不同则返回 conflict。投递次数 attempt 属于传输信息，
不能影响判断。快照中每个业务键至多一条。不假设记录已排序。
提示　对照消息队列的至少一次投递。区分业务版本与消费重试次数。
复盘　如果两个消费者同时读到空快照，靠这个判断能保证只写一次吗？
"""

from dataclasses import replace

from .team import Delivery

HOOK = "delivery"


def solve(records: tuple[Delivery, ...], incoming: Delivery) -> str:
    raise NotImplementedError("TODO LAB-20")


def check():
    first = Delivery("A", 2, "disk", (2, 1), 1)
    records = (first, replace(first, ticket="B", version=3))
    assert solve((), first) == "accept", "首次"
    assert solve(records, replace(first, attempt=9)) == "duplicate", "传输重试"
    assert solve(records, replace(first, ticket="B")) == "accept", "另一工单"
    assert solve(records, replace(first, version=3)) == "accept", "新版本"
    assert solve(records, replace(first, body="Disk")) == "conflict", "正文变化"
    assert solve(records, replace(first, refs=(1, 2))) == "conflict", "引用顺序变化"
    assert solve(records, records[1]) == "duplicate", "非首条命中"
