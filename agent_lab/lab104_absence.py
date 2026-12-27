"""LAB-104 · 哪些证据足以让 Agent 报告某类日志没有出现？

rows 是本次授权查询已返回的日志，code 按大小写精确匹配。full_window 表示
实际查询时间覆盖了整个请求区间，exhausted 表示确定读完该快照内所有可读页。
若有匹配记录，返回 found。无匹配时，只有时间完整且已读完才返回 absent，
其余返回 unknown。单页条数被调小不会自动缩短时间范围。
提示　类比 Java Stream 的短路操作，证明存在与证明不存在分别需要看多少记录？
复盘　即使返回 absent，为什么还要在自然语言报告中说明快照的时间和采集延迟？
"""

from .logtool import Log

HOOK = "absence"


def solve(rows: tuple[Log, ...], code: str, full_window: bool, exhausted: bool) -> str:
    raise NotImplementedError("TODO LAB-104")


def check():
    rows = (Log(2, "api", 9, "ERR_TIMEOUT"), Log(1, "api", 8, "ERR"))
    for full, done in ((False, False), (False, True), (True, False), (True, True)):
        assert solve(rows, "ERR", full, done) == "found", "一条匹配即可证明存在"
    assert solve(rows[:1], "ERR", True, True) == "absent", "不做前缀匹配"
    assert solve(rows, "err", True, True) == "absent"
    assert solve((), "ERR", True, True) == "absent"
    assert solve((), "ERR", False, True) == "unknown"
    assert solve(rows, "OK", True, False) == "unknown"
    assert solve((), "OK", False, False) == "unknown"
