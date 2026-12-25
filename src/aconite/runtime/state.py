"""第 9 周 · 任务与执行状态。"""

# ACN-057 · 任务身份
# 任务编号跨重试保持不变。版本表达每次状态变化，步数只统计实际开始的动作，二者不能混作幂等键。
from dataclasses import dataclass, replace
from enum import StrEnum


class Phase(StrEnum):
    NEW = "new"
    RUNNING = "running"
    WAITING = "waiting"
    DONE = "done"
    CANCELLED = "cancelled"
    FAILED = "failed"


@dataclass(frozen=True)
class Task:
    key: str
    goal: str
    phase: Phase = Phase.NEW
    version: int = 0
    steps: int = 0
    tokens: int = 0
    pending: str | None = None


# ACN-058 · 合法过渡
# 只列出允许的边，未列出的终态没有出口。等待中不应丢弃未决回执，撤销任务也不等于撤回外部动作。
EDGES = {
    Phase.NEW: {Phase.RUNNING, Phase.CANCELLED},
    Phase.RUNNING: {Phase.WAITING, Phase.DONE, Phase.CANCELLED, Phase.FAILED},
    Phase.WAITING: {Phase.RUNNING, Phase.CANCELLED, Phase.FAILED},
}


def transition(task: Task, target: Phase) -> Task:
    if target not in EDGES.get(task.phase, ()) or task.pending:
        raise ValueError("当前状态或未决动作阻止过渡")
    return replace(task, phase=target, version=task.version + 1)


# ACN-059 · 资源预算
# 使用外部传入的绝对截止时间，恢复进程时不会重新获得一整段执行时间。计量与预算需使用同一种单位。
@dataclass(frozen=True)
class Quota:
    steps: int
    tokens: int
    deadline: float

    def permits(self, task: Task, now: float, reserve: int) -> bool:
        return (0 <= reserve <= self.tokens - task.tokens
                and task.steps < self.steps and now < self.deadline)


# ACN-060 · 发起动作
# 先记录即将发生的动作，随后才交给执行器。同一快照只允许一个未决操作，避免后来的结果覆盖先前回执。
def begin(task: Task, operation: str, quota: Quota, now: float, reserve: int = 0) -> Task:
    if task.phase != Phase.RUNNING or task.pending or not operation.strip():
        raise ValueError("当前不能开始动作")
    if not quota.permits(task, now, reserve):
        raise TimeoutError("预算耗尽")
    return replace(task, pending=operation, steps=task.steps + 1, version=task.version + 1)


# ACN-061 · 结果入账
# 回执必须对应当前动作。即使实际消耗高于预估也照实入账，下一步再阻止超额执行。
def settle(task: Task, operation: str, used: int) -> Task:
    if not task.pending or task.pending != operation or used < 0:
        raise ValueError("回执不匹配")
    return replace(task, pending=None, tokens=task.tokens + used, version=task.version + 1)


# ACN-062 · 取消边界
# 中断只在安全边界生效。有未决外部操作时返回需要对账的信号，不能凭调用者超时断言失败。
def cancel(task: Task) -> Task:
    if task.pending:
        raise RuntimeError("请先核实未决操作")
    if task.phase not in EDGES:
        return task
    return transition(task, Phase.CANCELLED)


# ACN-063 · 驱动决策
# 恢复时根据同一份快照判断下一步。对账优先于新任务和预算判断，避免额度耗尽后忽略已发生的副作用。
def next_action(task: Task, quota: Quota, now: float) -> str:
    if task.pending:
        return "reconcile"
    if task.phase not in EDGES:
        return "stop"
    if not quota.permits(task, now, 0):
        return "exhausted"
    return {Phase.NEW: "start", Phase.WAITING: "wait", Phase.RUNNING: "decide"}[task.phase]
