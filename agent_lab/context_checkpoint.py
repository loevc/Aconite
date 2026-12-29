"""并行诊断会话的离线恢复。每条流的位置从 1 开始。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Dependency:
    stream: str
    position: int
    source: str
    required: int


CASES = {"checkpoint-demo": (), "checkpoint-cascade": (421,), "checkpoint-catchup": (421,)}


def checkpoint_edges():
    return (Dependency("report", 2, "analysis", 3),
            Dependency("analysis", 2, "tools", 4),
            Dependency("report", 1, "tools", 1))


def play(policy, case):
    if case == "checkpoint-demo":
        return ("工具、分析、报告三条流分别落盘到第 3、4、3 条。",
                "分析第 2 条依赖工具第 4 条，报告第 2 条依赖分析第 3 条。",
                "报告第 1 条只依赖工具第 1 条。重启后每条流最多能读到哪里？")
    recover = policy.consistent_prefixes
    if recover is None:
        raise ValueError("需要 LAB-421")
    edges = checkpoint_edges()
    before = recover({"tools": 3, "analysis": 4, "report": 3}, edges)
    if before != {"tools": 3, "analysis": 1, "report": 1}:
        raise ValueError("分析回退后要重新检查报告，不能留下依赖缺失的后缀")
    lines = ("恢复工具 3 条、分析 1 条、报告 1 条。其余记录仍保留在原日志中。",)
    if case == "checkpoint-catchup":
        after = recover({"tools": 4, "analysis": 4, "report": 3}, edges)
        if after != {"tools": 4, "analysis": 4, "report": 3}:
            raise ValueError("工具日志补齐后，请从原始落盘位置重新计算")
        return (*lines, "工具第 4 条落盘后，分析和报告都能完整恢复。")
    return lines
