"""LAB-24 · 哪个信号最先结束这次读取？

每次读取前调用。previous 是上次到达时刻，arrival 是下一块计划到达时刻，
deadline 是整次请求的绝对截止时刻，idle 是两次到达间的最大等待时长。
cancel 是取消时刻，None 表示未取消。单位均为非负整数毫秒，时钟从零开始。
arrival 早于 previous 时抛 ValueError。否则按最早发生的事件返回字符串。
同一时刻优先级依次为 cancel、deadline、idle、read。过去的取消或截止也保留原时间。
提示　对比 Go context 的 Deadline 与连接读超时。哪些量是绝对时刻？
复盘　若只限制相邻两块的等待，持续发送很小的片段会造成什么问题？
"""

HOOK = "deadline"


def solve(previous: int, arrival: int, deadline: int, idle: int, cancel: int | None) -> str:
    raise NotImplementedError("TODO LAB-24")


def check():
    for args, expected in (
        ((0, 4, 10, 5, None), "read"),
        ((4, 7, 10, 5, 9), "read"),
        ((4, 9, 12, 5, None), "idle"),
        ((4, 12, 9, 5, 10), "deadline"),
        ((4, 9, 9, 5, 9), "cancel"),
        ((1, 20, 10, 4, 8), "idle"),
        ((0, 0, 0, 0, 0), "cancel"),
        ((8, 10, 5, 2, 6), "deadline"),
        ((8, 11, 20, 4, 3), "cancel"),
    ):
        assert solve(*args) == expected, args
    try:
        solve(5, 4, 12, 6, None)
    except ValueError:
        return
    raise AssertionError("时钟倒退")
