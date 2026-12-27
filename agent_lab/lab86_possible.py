"""LAB-86 · 查到 no space 就能断言磁盘已满吗？

catalog 内原因名称唯一，每项 predictions 对每种工具恰有一个预测。
events 是同一现场、同一时间点的成功观察，工具均在预测表中。
返回所有与每条观察都完全一致的原因名称，按目录顺序排列成元组。
没有观察时保留全部候选。重复相同观察不改变结果；同一工具有矛盾的观察
则没有候选成立。空结果意味着假设不足，不要强选一个最像的原因。
提示　类比 Java 中逐项判断一组约束，注意没有测量与测量值为空的区别。
复盘　为何在这个封闭目录内只剩一个候选，仍不能证明现实中只有这一种故障？
"""

from .diagnosis import Cause
from .runtime import Event

HOOK = "possible"


def solve(catalog: tuple[Cause, ...], events: tuple[Event, ...]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-86")


def check():
    up, down, empty = Event("s", "up"), Event("s", "down"), Event("l", "")
    catalog = (Cause("z", (down, empty)), Cause("a", (empty, up)),
               Cause("b", (down, Event("l", "up"))))
    assert solve(catalog, ()) == ("z", "a", "b")
    assert solve(catalog, (down, down)) == ("z", "b")
    assert solve(catalog, (empty, down)) == ("z",), "空字符串也是观察"
    assert solve(catalog, (down, up)) == (), "不能只看最后一条"
    assert solve(catalog, (Event("l", "down"),)) == (), "值必须匹配对应工具"
    assert solve((), (up,)) == ()
