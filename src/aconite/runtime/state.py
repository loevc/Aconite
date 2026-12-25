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
