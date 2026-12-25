"""ACN-022 从逐步决策转到先计划后执行。沿用第一周的模拟数据和第三周的授权。"""

from collections.abc import Mapping
from dataclasses import dataclass, field

from ..tools.access import Access, Grant
from ..tools.approval import Approvals
from ..tools.audit import Executor
from ..tools.catalog import Capability, Catalog
from ..tools.registry import Tool
from .diagnosis import GOAL, LABELS, report


@dataclass(frozen=True)
class Step:
    sensor: str
    purpose: str


def plan(goal: str) -> tuple[Step, ...]:
    """第一版只支持一个目标。模型生成的计划也需要逐步校验工具与资源。"""
    if goal != GOAL:
        raise ValueError("未支持的目标")
    return (
        Step("wsl", "确认运行环境"),
        Step("mysql", "确认服务状态"),
        Step("logs", "读取启动失败线索"),
        Step("disk", "独立核查空间"),
    )


class BudgetExceeded(Exception):
    """所有分支共享同一额度，回溯不会退还已发出的请求。"""


@dataclass
class Board:
    executor: Executor
    actor: Access
    limit: int
    calls: list[str] = field(default_factory=list)
    evidence: dict[str, str] = field(default_factory=dict)

    def read(self, name: str) -> str:
        if len(self.calls) >= self.limit:
            raise BudgetExceeded(name)
        self.calls.append(name)
        value = self.executor.execute(self.actor, name, {})
        self.evidence[name] = value
        return value


def workspace(snapshot: Mapping[str, str], limit: int = 6) -> Board:
    """只注册已知传感器，快照中即使包含其他键也不会获得新能力。"""
    data = dict(snapshot)
    names = {**LABELS, "archive": "归档日志"}
    catalog = Catalog(*(Capability(Tool(k, label, (), lambda key=k: data.get(key, "unknown")),
                                   "diagnosis", k) for k, label in names.items()))
    grants = frozenset(Grant(k, k, "read") for k in names)
    return Board(Executor(catalog, Approvals()), Access("reader", GOAL, grants, grants), limit)


def sequential(board: Board) -> str:
    """固定计划容易解释，但服务正常时也会多读两项，下一课按结果裁剪。"""
    for step in plan(board.actor.task):
        board.read(step.sensor)
    return report(board.evidence)
