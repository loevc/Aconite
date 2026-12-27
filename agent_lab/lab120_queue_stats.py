"""LAB-120 · 谁在队列里等得最久？

输入是有效终态记录，每个作业恰有一条。按 ticket 返回 Totals 字典。
started 是发起次数，failed 是其中失败的次数。start 为 None 表示未执行
便过期，只计入 expired。wait_ms 是所有作业从到达到开始的等待时间之和，
过期的算到 deadline，工具运行时间不算等待。保留全部过期的工单。
提示　类比 Java 的 Long 时间戳，区分 null 和数值 0。
复盘　只用已发起调用的监控数据，能否发现一个工单始终没拿到执行机会？
"""

from .scheduler import Job, Outcome, Totals

HOOK = "queue_stats"


def solve(outcomes: tuple[Outcome, ...]) -> dict[str, Totals]:
    raise NotImplementedError("TODO LAB-120")


def check():
    rows = (
        Outcome(Job("a", "X", "logs", 0, 1, 8), 0, True),
        Outcome(Job("b", "Y", "disk", 2, 7, 4), None, False),
        Outcome(Job("c", "X", "disk", 3, 12, 1), 8, False),
        Outcome(Job("d", "X", "status", 4, 6, 3), None, False),
    )
    assert solve(()) == {}
    expected = {"X": Totals(2, 1, 1, 7), "Y": Totals(0, 0, 1, 5)}
    assert solve(rows) == expected, "检查零时刻、失败与只含过期项的工单"
    assert solve(rows[::-1]) == expected
