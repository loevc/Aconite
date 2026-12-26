"""LAB-16 · 让采集角色按最小范围交接证据。

headers 按时间从旧到新排列，ref 为严格递增的正整数，可能有间隙。
仅考虑 status、logs、disk。每类只看最后一条，若最后一条不可分享，整类不交接，
不得退回旧的公开值。按原始先后顺序返回允许交接的 ref 元组，禁止重编号。
提示　类比带撤回标记的消息流。先滤掉撤回记录会复活什么？
复盘　为什么负责挑选引用的策略只收到元数据，而没有收到日志正文？
"""

from .team import Header

HOOK = "share"


def solve(headers: tuple[Header, ...]) -> tuple[int, ...]:
    raise NotImplementedError("TODO LAB-16")


def check():
    assert solve(()) == (), "空记录"
    headers = (Header(2, "logs", True), Header(4, "status", True),
               Header(7, "notes", True), Header(8, "disk", True))
    assert solve(headers) == (2, 4, 8), "仅交接诊断工具且保留原编号"
    hidden = headers + (Header(10, "logs", False),)
    assert solve(hidden) == (4, 8), "旧日志不能替代受限记录"
    assert solve(hidden + (Header(11, "logs", True),)) == (4, 8, 11), "再次公开"
    assert solve(headers + (Header(9, "status", True),)) == (2, 8, 9), "以新位置排序"
    assert solve((Header(1, "disk", False),)) == (), "无可见证据"
