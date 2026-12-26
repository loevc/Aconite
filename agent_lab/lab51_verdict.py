"""LAB-51 · 暂停后的工单应该转向哪里？

decision 来自已认证入口，ticket 是运行时存档。按以下顺序返回第一项命中的结果。
任务不在 WAITING、有未决动作、工单或版本不符、决定绑定了其他审批单，返回 stale。
决定时间晚于 now 或 now 已达到 ticket.expires，返回 renew。
approved 不是严格布尔值，返回 invalid。人工拒绝返回 cancel。
人工批准后若当前权限不再为 True，返回 denied。其余返回 resume。
时间均为可信的非负有限数。此题只判断，不修改状态或消费审批单。
提示　对照 Java 的状态机守卫。先判断这是哪一次暂停，再解释决定内容。
复盘　为什么需要重新申请时，不能替旧审批单延长过期时间？
"""

from dataclasses import replace

from src.aconite.runtime.human import Decision, Ticket
from src.aconite.runtime.state import Phase, Task

HOOK = "verdict"


def solve(task: Task, ticket: Ticket, decision: Decision, now: float, allowed: bool) -> str:
    raise NotImplementedError("TODO LAB-51")


def check():
    task = Task("A", "review", Phase.WAITING, version=3)
    ticket = Ticket("r", "A", 3, "lin", "{}", 10)
    yes = Decision(ticket, True, 6)
    no = Decision(ticket, False, 6)
    assert solve(task, ticket, yes, 6, True) == "resume", "决定时刻有效"
    assert solve(task, ticket, no, 7, False) == "cancel", "人工拒绝优先"
    assert solve(task, ticket, yes, 7, False) == "denied", "实时授权"
    assert solve(task, ticket, yes, 7, 1) == "denied", "权限必须是布尔真"
    assert solve(task, ticket, replace(yes, approved=1), 7, True) == "invalid", "严格布尔值"
    for now in (5, 10, 11):
        assert solve(task, ticket, no, now, False) == "renew", "先检查时间"
    for change in ({"version": 4}, {"key": "B"}, {"phase": Phase.DONE}, {"pending": "x"}):
        assert solve(replace(task, **change), ticket, yes, 11, True) == "stale", change
    for change in ({"id": "z"}, {"reviewer": "bob"}, {"payload": "[]"}, {"expires": 20}):
        other = replace(yes, ticket=replace(ticket, **change))
        assert solve(task, ticket, other, 7, True) == "stale", change
