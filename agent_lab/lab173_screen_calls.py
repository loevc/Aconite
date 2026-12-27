"""LAB-173 一批调用能否按原计划执行？

按优先级返回一个字符串，整批共同进退。工具名精确匹配。
1. reject  空批、空白 key、重复 key（按原串）或任意工具未展示、未获授权。
2. refresh  调用的工具已下架或定义发生变化。授权表与在线目录独立更新。
3. execute  其余情况。允许不同 key 调用相同工具。

提示：类比 Java 请求过滤器。遇到第一处过期就返回，会遗漏后面的权限错误吗？
复盘：若先执行第一项再验证第二项，重提整批会带来什么问题？
"""

from .dialogue import Call

HOOK = "screen_calls"


def solve(calls: tuple[Call, ...], published: frozenset[str], current: frozenset[str],
          grants: frozenset[str], affected: frozenset[str]) -> str:
    raise NotImplementedError("TODO LAB-173")


def check():
    both = frozenset({"logs", "disk"})
    disk = frozenset({"disk"})
    logs = both - disk
    first = Call("a", "logs")
    pair = (first, Call("b", "disk"))
    for bad in ((), (Call("  ", "logs"),), (first, Call("a", "disk"))):
        assert solve(bad, both, both, both, logs) == "reject"
    assert solve(pair, both, both, logs, logs) == "reject"
    assert solve(pair, logs, both, both, logs) == "reject"
    assert solve(pair, both, disk, both, frozenset()) == "refresh"
    assert solve(pair, both, both, both, logs) == "refresh"
    assert solve((first, Call("b", "logs")), both, both, both, disk) == "execute"
