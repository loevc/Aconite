"""LAB-166 · 从共享回执中确认在途请求的最终结果。

pending 是发起记录或 None。mail 是同一工单内乱序投递的记录元组。
无在途请求或没有相同 ticket 的记录时返回 None，其他编号全部忽略。
同编号记录必须是同工具的回执（received 非 None），否则抛 ValueError。
内容完全相同的重投只返回一条。若同编号有不同回执，抛 ValueError，
不能以最早、最晚或非空者为准。具体证据范围由 LAB-165 重放时核验。
提示　类似 Go 消费者按请求 ID 对账，收到第一份成功回执还不能提前退出。
复盘　将“暂未找到回执”当作“成功返回空集”，会引起什么重复操作？
"""

from .continuation import Entry

HOOK = "reconcile_probe"


def solve(pending: Entry | None, mail: tuple[Entry, ...]) -> Entry | None:
    raise NotImplementedError("TODO LAB-166")


def check():
    start = Entry("a", "read", None)
    empty = Entry("a", "read", frozenset())
    done = Entry("a", "read", frozenset({"x"}))
    other = Entry("b", "read", frozenset({"y"}))
    assert solve(None, (done, empty)) is None
    assert solve(start, ()) is None
    assert solve(start, (other,)) is None
    assert solve(start, (other, empty, empty)) == empty
    assert solve(start, (done, other, Entry("a", "read", frozenset({"x"})))) == done
    for mail in ((start,), (done, empty), (empty, done), (done, start),
                 (done, Entry("a", "other", done.received))):
        try:
            solve(start, mail)
        except ValueError:
            continue
        raise AssertionError("不能用不一致的回执结束在途请求")
