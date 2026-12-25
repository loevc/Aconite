"""ACN-028 同一现场、同一读取额度，观察不同调度方式的成本和停止原因。"""

from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from .backtrack import backtrack
from .dag import execute_graph
from .diagnosis import GOAL, READ, SNAPSHOT, diagnose, sensors
from .loop import Limits, run
from .plan import Board, BudgetExceeded, sequential, workspace
from .routing import routed
from .team import collaborate


@dataclass(frozen=True)
class Outcome:
    reason: str
    calls: tuple[str, ...]
    answer: str
    resolved: bool


def outcome(reason: str, calls: tuple[str, ...], answer: str, evidence: dict[str, str]) -> Outcome:
    """课程中的成功指已经交付有充分证据的结论。没有证据时主动停止仍有价值。"""
    healthy = evidence.get("wsl") == "running" and evidence.get("mysql") == "running"
    # 只有实际读取归档且主日志不可得时才能用备用来源。
    log = evidence.get("logs", "unknown")
    if log == "unknown":
        log = evidence.get("archive")
    full = (evidence.get("wsl") == "running" and evidence.get("mysql") == "stopped"
            and log == "no space" and evidence.get("disk") == "100%")
    delivered = bool(answer) and reason not in {"abstained", "rejected"}
    return Outcome(reason, calls, answer, delivered and (healthy or full))


def baseline(snapshot: Mapping[str, str], limit: int) -> Outcome:
    """第一周普通循环使用相同的调用上限，直接回答本身不消耗工具额度。"""
    result = run(GOAL, diagnose, sensors(snapshot), READ, Limits(calls=limit))
    evidence = {o.call.name: o.result for o in result.history if not o.failed}
    calls = tuple(o.call.name for o in result.history)
    return outcome(result.reason, calls, result.answer, evidence)


def graph_strategy(board: Board) -> tuple[str, str]:
    result = execute_graph(board)
    return result.status["summary"], result.answer


def team_strategy(board: Board) -> tuple[str, str]:
    result = collaborate(board)
    return result.status, result.answer


Strategy = Callable[[Board], tuple[str, str]]
STRATEGIES: dict[str, Strategy] = {
    "plan": lambda board: ("finished", sequential(board)),
    "tree": routed,
    "backtrack": backtrack,
    "dag": graph_strategy,
    "team": team_strategy,
}


def compare(snapshot: Mapping[str, str], limit: int = 6) -> dict[str, Outcome]:
    """每个方案新建工作区。共享实例会让先运行的方案替后续方案支付采集成本。"""
    if limit < 0:
        raise ValueError("调用额度不能为负")
    results = {"loop": baseline(snapshot, limit)}
    for name, strategy in STRATEGIES.items():
        board = workspace(snapshot, limit)
        try:
            reason, answer = strategy(board)
        except BudgetExceeded:
            reason, answer = "call_limit", ""
        results[name] = outcome(reason, tuple(board.calls), answer, board.evidence)
    return results


def summarize(snapshots: list[Mapping[str, str]], limit: int = 6) -> dict[str, dict]:
    """按任务等权汇总。读取次数是教学成本单位，无法直接换算成延迟或货币。"""
    batches = [compare(snapshot, limit) for snapshot in snapshots]
    if not batches:
        return {}
    summary = {}
    for name in batches[0]:
        runs = [batch[name] for batch in batches]
        summary[name] = {
            "resolution_rate": sum(r.resolved for r in runs) / len(runs),
            "mean_calls": sum(len(r.calls) for r in runs) / len(runs),
            "stops": dict(Counter(r.reason for r in runs)),
        }
    return summary


if __name__ == "__main__":
    # 三种教学现场强调不同的取舍。改变现场比例会影响整体排序。
    from pprint import pprint

    pprint(summarize([
        SNAPSHOT,
        {"wsl": "running", "mysql": "running"},
        {**SNAPSHOT, "logs": "unknown", "archive": "no space"},
    ]))
