"""LAB-32 · 从落盘的成功观察重建运行时检查点。

本题只处理每一步都成功且尚未提交最终报告的运行。每次观察恰好消耗一次尝试、
一个决策步。按输入顺序验证每条 Entry 都属于 task，序号严格从 1 连续增长，
条数等于 head 且不超过 limit。head 和 limit 是非负整数。任一条件不满足抛 ValueError。
合法时返回 Checkpoint，保留观察顺序、工具名尝试序列、已用步数与原始总上限。
禁止排序修复或跳过脏行。工具名和值由受信的模拟采集器产生。
提示　类比重放 Kafka 分区时校验 offset。数据库读出的记录数能证明中间没缺项吗？
复盘　如果允许超时后重试，还需要落盘哪些信息才能恢复 LAB-07 的预算？
"""

from .journal import Entry
from .runtime import Checkpoint, Event

HOOK = "restore"


def solve(task: str, head: int, rows: tuple[Entry, ...], limit: int) -> Checkpoint:
    raise NotImplementedError("TODO LAB-32")


def check():
    a = Event("status", "stopped")
    b = Event("logs", "no space")
    first, second = Entry("A", 1, a), Entry("A", 2, b)
    pair = (first, second)
    assert solve("A", 0, (), 4) == Checkpoint((), (), 0, 4), "空检查点"
    assert solve("A", 2, pair, 2) == Checkpoint((a, b), ("status", "logs"), 2, 2), "刚好耗尽"
    repeat = (first, Entry("A", 2, a))
    assert solve("A", 2, repeat, 5) == Checkpoint((a, a), ("status", "status"), 2, 5), "保留重查"
    for head, rows, limit in ((1, pair, 5), (3, pair, 5), (2, pair, 1), (1, (second,), 5),
                              (2, pair[::-1], 5), (2, (first, first), 5),
                              (2, (first, Entry("B", 2, b)), 5), (2, (first, Entry("A", 3, b)), 5)):
        try:
            solve("A", head, rows, limit)
        except ValueError:
            continue
        raise AssertionError((head, rows, limit))
