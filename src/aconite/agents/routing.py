"""ACN-023 将固定顺序拆为条件边。未知值必须保留，不能当成正常或故障。"""

from dataclasses import dataclass

from .diagnosis import report
from .plan import Board


@dataclass(frozen=True)
class Node:
    sensor: str
    branches: dict[str, "Node | str"]


# 叶子表达停止原因，报告仍由观察值生成。日志缺失时暂时无法深入。
DISK = Node("disk", {"100%": "evidence_collected"})
LOGS = Node("logs", {"no space": DISK})
SERVICE = Node("mysql", {"running": "healthy", "stopped": LOGS})
ROOT = Node("wsl", {"running": SERVICE, "stopped": "environment_down"})


def follow(board: Board, start: Node = ROOT) -> str:
    """每访问一个节点消耗一次额度。即使外部拼错了环形路由也会被预算截断。"""
    cursor = start
    while isinstance(cursor, Node):
        observed = board.read(cursor.sensor)
        cursor = cursor.branches.get(observed, "insufficient")
    return cursor


def routed(board: Board) -> tuple[str, str]:
    reason = follow(board)
    return reason, report(board.evidence)
