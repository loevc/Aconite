"""并行诊断会话的离线恢复。每条流的位置从 1 开始。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Dependency:
    stream: str
    position: int
    source: str
    required: int


CASES = {"checkpoint-demo": (), "checkpoint-cascade": (421,), "checkpoint-catchup": (421,),
         "checkpoint-fetch-demo": (), "checkpoint-fetch-limit": (422,),
         "checkpoint-fetch-flow": (421, 422),
         "checkpoint-gap-demo": (), "checkpoint-gap-chain": (423,),
         "checkpoint-gap-flow": (422, 423)}


def checkpoint_edges():
    return (Dependency("report", 2, "analysis", 3),
            Dependency("analysis", 2, "tools", 4),
            Dependency("report", 1, "tools", 1))


def fetch_scene(policy, case):
    if case == "checkpoint-fetch-demo":
        return ("报告已落盘到第 3 条，只需恢复到第 2 条。它依赖分析第 3 条，分析只落盘了 1 条。",
                "分析第 2 条依赖工具第 4 条，工具已落盘 3 条。报告第 3 条另需工具第 8 条。",
                "归档只有工具前 4 条和分析前 4 条。能否恢复目标？最少要读取哪些记录？")
    plan = policy.plan_prefix_fetch
    if plan is None:
        raise ValueError("需要 LAB-422")
    durable = {"tools": 3, "analysis": 1, "report": 3}
    ceiling = {"tools": 4, "analysis": 4, "report": 3}
    edges = (*checkpoint_edges(), Dependency("report", 3, "tools", 8))
    if plan(durable.copy(), ceiling.copy(), {"report": 3}, edges) is not None:
        raise ValueError("报告第 3 条所需的工具记录已超出归档范围")
    spans = plan(durable.copy(), ceiling.copy(), {"report": 2}, edges)
    if spans != (("analysis", 2, 3), ("tools", 4, 4)):
        raise ValueError("请检查分析前缀的间接依赖，避免多读无关后缀")
    lines = ("只需补读分析第 2 至 3 条和工具第 4 条。",)
    if case == "checkpoint-fetch-flow":
        if policy.consistent_prefixes is None:
            raise ValueError("需要 LAB-421")
        for stream, _, end in spans:
            durable[stream] = end
        if policy.consistent_prefixes(durable, edges) != {"tools": 4, "analysis": 3, "report": 2}:
            raise ValueError("补读后仍须隔离报告第 3 条")
        return (*lines, "目标报告已可恢复。第 3 条虽然在本地，仍缺少上游证据。")
    return lines


def gap_scene(policy, case):
    if case == "checkpoint-gap-demo":
        return ("报告第 2 条需要分析第 3 条。分析第 2 条需要工具第 4 条，归档只到工具第 3 条。",
                "报告第 3 条另需工具第 8 条。只恢复前两条报告时，应该引用哪几条依赖？")
    explain = policy.explain_prefix_gap
    if explain is None:
        raise ValueError("需要 LAB-423")
    edges = (*checkpoint_edges(), Dependency("report", 3, "tools", 8))
    ceiling = {"tools": 3, "analysis": 4, "report": 3}
    target = {"report": 2}
    if case == "checkpoint-gap-flow":
        plan = policy.plan_prefix_fetch
        if plan is None:
            raise ValueError("需要 LAB-422")
        local = {"tools": 3, "analysis": 1, "report": 3}
        if plan(local, ceiling.copy(), target.copy(), edges) is not None:
            raise ValueError("工具第 4 条无法补齐，不能给出部分计划")
    chain = explain(ceiling.copy(), target, edges)
    if chain != (0, 1):
        raise ValueError("目标只要求报告前两条，请从分析前缀追到真正缺失的工具记录")
    if explain(ceiling.copy(), {"report": 3}, edges) != (3,):
        raise ValueError("扩大目标后，已有更短的直接阻断证据")
    if explain({**ceiling, "tools": 4}, {"report": 2}, edges) is not None:
        raise ValueError("归档补齐后，原目标已无缺口")
    return ("恢复前两条报告受阻。报告第 2 条需要分析前 3 条，其中第 2 条需要工具第 4 条。",
            "扩大目标到第 3 条后，可直接指出它需要工具第 8 条。")


def play(policy, case):
    if case.startswith("checkpoint-gap-"):
        return gap_scene(policy, case)
    if case.startswith("checkpoint-fetch-"):
        return fetch_scene(policy, case)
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
