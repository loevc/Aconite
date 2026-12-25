"""ACN-025 将依赖与执行分离。先检查整张图，避免执行到一半才发现环。"""

from dataclasses import dataclass
from graphlib import CycleError, TopologicalSorter

from ..tools.registry import ToolError
from .diagnosis import report
from .plan import Board

Graph = dict[str, tuple[str, ...]]
DIAGNOSIS = {"wsl": (), "mysql": ("wsl",), "logs": ("mysql",), "disk": ("mysql",),
             "summary": ("logs", "disk")}


def layers(graph: Graph) -> list[tuple[str, ...]]:
    # TopologicalSorter 会自动创建未声明的前置节点，这里拒绝拼错的工具名称。
    missing = {p for deps in graph.values() for p in deps} - graph.keys()
    if missing:
        raise ValueError(f"缺失依赖 {sorted(missing)}")
    order = TopologicalSorter(graph)
    try:
        order.prepare()
    except CycleError as exc:
        raise ValueError("计划包含循环依赖") from exc
    result = []
    while order.is_active():
        group = tuple(sorted(order.get_ready()))
        result.append(group)
        order.done(*group)  # 这里只有静态排层，真实执行结果在下面记录。
    return result


@dataclass(frozen=True)
class GraphResult:
    status: dict[str, str]
    answer: str


def execute_graph(board: Board, graph: Graph | None = None) -> GraphResult:
    graph = DIAGNOSIS if graph is None else graph
    status = {}
    answer = ""
    for group in layers(graph):
        # 同层逻辑上独立。这里仍顺序读取，避免并发争用可变预算与审计列表。
        for name in group:
            if any(status[p] != "ok" for p in graph[name]):
                status[name] = "blocked"
                continue
            if name == "summary":
                answer = report(board.evidence)
                status[name] = "ok"
                continue
            try:
                result = board.read(name)
                status[name] = "missing" if result == "unknown" else "ok"
            except ToolError:
                status[name] = "failed"
            # 权限拒绝、预算耗尽中断整张图。仅普通采集失败允许兄弟节点继续。
    return GraphResult(status, answer or report(board.evidence))
