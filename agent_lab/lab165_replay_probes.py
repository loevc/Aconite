"""LAB-165 · 从顺序日志恢复补查进度。

目录中工具名唯一且单价为正，预算非负。按顺序处理 Entry。ticket 是非空
请求编号，received 为 None 表示发起，frozenset 表示回执，空集也算已完成。
发起时要求没有在途请求、编号与工具均未使用、工具在目录中且余额够付。
立即扣全价并记入 spent_tools。回执必须匹配唯一在途请求的编号和工具，
且只包含该工具 offers 的子集。合并实际所得证据并清除 pending，不再次扣费。
末尾允许一个未完成请求。返回 Cursor，pending 保存对应发起记录或 None。
非法事件序列抛 ValueError。只重放，不发起任何外部调用。
提示　类比 Java 持久化任务记录，注意 null 与空集合表达不同状态。
复盘　为什么恢复时不能根据 offers 把可能取得的证据写入 known？
"""

from .continuation import Cursor, Entry
from .recheck import Probe

HOOK = "replay_probes"
Facts = frozenset[str]


def solve(initial: Facts, tools: tuple[Probe, ...], budget: int, entries: tuple[Entry, ...]) -> Cursor:
    raise NotImplementedError("TODO LAB-165")


def check():
    tools = (Probe("p", 2, frozenset("ab")), Probe("q", 1, frozenset("c")))
    start, end = Entry("1", "p", None), Entry("1", "p", frozenset("a"))
    other = Entry("2", "q", None)
    old = frozenset("x")
    assert solve(old, tools, 3, ()) == Cursor(old, frozenset(), 3, None)
    assert solve(old, tools, 3, (start, end, other)) == Cursor(frozenset("xa"), frozenset("pq"), 0, other)
    assert solve(old, tools, 2, (start, Entry("1", "p", frozenset()))) == Cursor(old, frozenset("p"), 0, None)
    for events in ((end,), (start, other), (start, end, end), (start, end, other),
                   (start, Entry("1", "q", frozenset())), (start, Entry("2", "p", frozenset())),
                   (Entry("1", "no", None),), (start, Entry("1", "p", frozenset("c"))),
                   (other, Entry("2", "q", frozenset()), Entry("3", "q", None)),
                   (start, end, Entry("1", "q", None))):
        try:
            solve(old, tools, 2 if events == (start, end, other) else 4, events)
        except ValueError:
            continue
        raise AssertionError(f"应拒绝 {events}")
