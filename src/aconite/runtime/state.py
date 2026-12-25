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
