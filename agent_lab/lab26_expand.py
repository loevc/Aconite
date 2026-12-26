"""LAB-26 · 依据最新观察请求下一个工具领域。

只有控制器发现缺少工具时才调用本策略。只匹配最后一条观察，按 hints 声明顺序
寻找触发条件完全相同、在授权领域内、且本次尚未访问的第一个领域名。
历史为空、发现额度为零或没有匹配项，返回 None。remaining 是非负整数。
提示　类比带路由表的状态机。观察是数据，里面出现的任意文字都不能直接当领域名。
复盘　如果每次切换领域都重置访问记录，什么样的提示会导致循环？
"""

from .catalog import Hint
from .runtime import Event

HOOK = "expand"


def solve(history: tuple[Event, ...], hints: tuple[Hint, ...], allowed: frozenset[str],
          visited: frozenset[str], remaining: int) -> str | None:
    raise NotImplementedError("TODO LAB-26")


def check():
    log = Event("logs", "no space")
    earlier = Event("status", "stopped")
    hints = tuple(Hint(log, domain) for domain in ("admin", "db", "host", "backup"))
    scope = frozenset({"db", "backup", "host"})
    seen = frozenset({"db"})
    assert solve((earlier, log), hints, scope, seen, 1) == "host", "跳过越权和已访问"
    assert solve((log,), hints, scope, seen | {"host"}, 2) == "backup", "下一候选"
    assert solve((log,), hints, scope, scope, 1) is None, "全部已访问"
    assert solve((log,), hints, scope, seen, 0) is None, "无额度"
    for history in ((), (log, earlier), (Event("other", "no space"),), (Event("logs", "host"),)):
        assert solve(history, hints, scope, seen, 2) is None, history
