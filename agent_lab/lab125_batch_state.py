"""LAB-125 · 三次成功读取是否描述同一现场？

required 非空且无重复。每个工具必须恰好出现一次，顺序不限。缺失、重复、
多余工具或跨主机一律返回 reject，优先于版本判断。其余情况中，同一主机
若启动标识 boot 或修订号 revision 不一致，返回 retry，否则返回 accept。
约定每次重启生成新 boot，同一次启动内每次相关变更都递增 revision。
每个工具原子读取数据和版本。值相同不代表版本相同。
提示　类比 Java 乐观锁，想想进程重启后版本号从头计数会发生什么。
复盘　如果某个写入路径绕过版本更新，哪些断言将不再可靠？
"""

from .consistency import Reading, Version
from .runtime import Event

HOOK = "batch_state"


def solve(batch: tuple[Reading, ...], required: tuple[str, ...]) -> str:
    raise NotImplementedError("TODO LAB-125")


def check():
    v = Version("x", "one", 0)
    a = Reading(v, Event("a", "ok"))
    b = Reading(v, Event("b", "ok"))
    pair = ("a", "b")
    assert solve((b, a), pair) == "accept"
    assert solve((a,), ("a",)) == "accept"
    for other in (Version("x", "two", 0), Version("x", "one", 1)):
        changed = Reading(other, b.event)
        assert solve((a, changed), pair) == "retry"
        assert solve((a, b, changed), pair) == "reject"
    foreign = Reading(Version("y", "two", 1), b.event)
    for bad in ((), (a,), (a, a), (a, foreign), (a, b, Reading(v, Event("c", "ok")))):
        assert solve(bad, pair) == "reject"
