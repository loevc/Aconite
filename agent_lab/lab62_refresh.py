"""LAB-62 · 判断状态记忆能否用于安排下一次只读诊断。

rows 是当前状态的并列证据。空集、值不一致、ttl 非正或任一证据不在新鲜期，
都必须复查，返回 True。仅当全部有效且值一致时返回 False。
每条证据从 effective 起有效 ttl 分钟，左闭右开。未来生效或未来入库的
证据一律触发复查。迟到的消息不会延长新鲜期。
提示　类比 Go 的缓存过期判断，使用参数中的逻辑时钟，别读取系统时间。
复盘　有多份独立来源一致时，能否让高风险写操作直接使用这个布尔结果？
"""

from .timeline import Record

HOOK = "refresh"


def solve(rows: tuple[Record, ...], now: int, ttl: int) -> bool:
    raise NotImplementedError("TODO LAB-62")


def check():
    a = Record("a", "status", "up", 5, 8)
    b = Record("b", "status", "up", 5, 6)
    c = Record("c", "status", "down", 5, 7)
    assert solve((a, b), 8, 4) is False, "一致且未过期"
    assert solve((a,), 9, 4) is True, "迟到不续期"
    assert solve((a, c), 8, 4) is True, "冲突"
    assert solve((), 8, 4) is True
    assert solve((b,), 6, 0) is True
    assert solve((a,), 7, 4) is True, "未来入库"
    assert solve((Record("d", "status", "up", 9, 6),), 8, 4) is True
    assert solve((Record("e", "status", "up", 8, 8),), 8, 1) is False
