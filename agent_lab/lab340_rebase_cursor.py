"""LAB-340 订阅队列重排后，怎样接着上一轮检查？

before 和 after 分别是变更前后的不可变快照。cursor 是 LAB-339 返回的旧队列
下轮起点，要求是合法零基整数下标，排除 bool。旧队列为空时只允许 0。
每份快照内 token 必须是非空字符串且唯一，区分大小写，按原值比较。
两份快照均需完整验证，任何非法输入都抛 ValueError。其余字段可信。

从 cursor 开始按旧队列顺序向前检查，越过队尾后从头继续，最多一圈。
返回第一个延续至新快照的窗口在 after 中的零基下标。没有延续窗口时返回 0，
包括任一快照为空的情况。延续要求 token、who、epoch、version 全部一致。
seen 是可变的阅读进度，不影响身份。此函数只定位，不迁移进度或授予读取权限。

目标为平均 O(len(before) + len(after)) 时间。想想 Java HashMap 中的键
应该包含什么，哪些字段只用于检查重复。复盘：如果每轮都重排，单靠保留
下一位能否保证所有窗口在固定轮数内得到检查？尝试举一个反例。
"""

from dataclasses import replace

from .answer_signals import READER, Subscription
from .subscription_queue import SubscriptionWindow

HOOK = "rebase_cursor"
Queue = tuple[SubscriptionWindow, ...]


def solve(before: Queue, cursor: int, after: Queue) -> int:
    raise NotImplementedError("TODO LAB-340")


def check():
    sub = Subscription(READER, 3, 7, 0)
    a, b, c, d, x = (SubscriptionWindow(name, sub) for name in "ABCDX")
    old = (a, b, c, d)

    def expect(before, cursor, after, expected):
        result = solve(before, cursor, after)
        assert type(result) is int and result == expected, (cursor, expected, result)

    expect((), 0, (), 0)
    expect((), 0, old, 0)
    expect(old, 3, (), 0)
    expect(old, 1, (x, replace(b, token="b")), 0)
    expect(old, 2, (d, b, x, replace(c, sub=replace(sub, seen=5))), 3)
    expect(old, 2, (b, d, a), 1)
    expect(old, 3, (b, x, a), 2)
    for change in (replace(sub, epoch=4), replace(sub, version=8),
                   replace(sub, who=replace(READER, viewer="乙")),
                   replace(sub, who=replace(READER, tenant="南")),
                   replace(sub, who=replace(READER, ticket="T8"))):
        expect(old, 1, (replace(b, sub=change), d, c), 2)

    def invalid(before, cursor, after):
        try:
            solve(before, cursor, after)
        except ValueError:
            return
        raise AssertionError("检查游标和两份快照的所有窗口标识")

    for cursor in (-1, 4, 1.0, True):
        invalid(old, cursor, ())
    invalid((), 1, old)
    for bad in (replace(b, token=""), replace(b, token=3), replace(b, sub=replace(sub, seen=9))):
        invalid((a, b, bad), 0, old)
        invalid(old, 0, (a, b, bad))
        invalid((), 0, (a, b, bad))
