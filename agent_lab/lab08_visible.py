"""LAB-08 · 记忆检索前先隔离数据。

返回归档中属于当前用户和当前会话的全部笔记 ID，按原始顺序组成元组。
ID 全局唯一。用户和会话标识严格区分大小写，不做修剪。任一请求标识为空或全空白时，
返回空元组，即使归档存在这样的脏数据。内容相同的不同笔记也要保留。
提示　想象 Redis 中不同用户都可能创建名为 default 的会话。
复盘　若先在全库取 Top-2 再过滤，会漏掉哪些合法笔记？
"""

from .memory import ARCHIVE, Note

HOOK = "visible"


def solve(notes: tuple[Note, ...], user: str, session: str) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-08")


def check():
    assert solve(ARCHIVE, "lin", "db") == ("m1", "m4", "m5"), "混合归档"
    assert solve(ARCHIVE, "yan", "db") == ("m2",), "同名会话"
    assert solve(ARCHIVE, "lin", "web") == ("m3",), "同一用户"
    for user in ("Lin", "lin ", "unknown"):
        assert solve(ARCHIVE, user, "db") == (), user
    assert solve((), "lin", "db") == (), "空归档"
    for user, session in [("", "db"), ("lin", "  "), (" ", "db"), ("lin", "")]:
        assert solve((Note("x", user, session, "bad"),), user, session) == (), "脏标识"
    pair = (Note("z", "u", "s", "same"), Note("a", "u", "s", "same"))
    assert solve(pair, "u", "s") == ("z", "a"), "按写入顺序保留不同来源"
