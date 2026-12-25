"""ACN-024 缺失证据时回到分叉点，改查归档。只回退推断，不抹去真实调用。"""

from .diagnosis import report
from .plan import Board
from .routing import DISK, follow


def backtrack(board: Board, max_paths: int = 2) -> tuple[str, str]:
    """仅对读取路径回溯。无权限或预算耗尽直接向上传播，不能通过备用路径绕过。"""
    if board.read("wsl") != "running":
        return "environment_unknown", report(board.evidence)
    if board.read("mysql") != "stopped":
        return "service_checked", report(board.evidence)

    # 两个分支共享前缀和总预算。候选路径可以丢弃，审计记录与已发请求不能撤销。
    prefix = board.evidence.copy()
    for source in ("logs", "archive")[:max(0, max_paths)]:
        value = board.read(source)
        if value == "unknown":
            continue
        selected = {**prefix, source: value}
        if value != "no space":
            # 已有明确但不同的线索时，不为支持预设结论而挑选另一个来源。
            return "other_cause", report(selected)
        reason = follow(board, DISK)
        selected["disk"] = board.evidence["disk"]
        return reason, report(selected, log_source=source)
    return "paths_exhausted", report(board.evidence)
