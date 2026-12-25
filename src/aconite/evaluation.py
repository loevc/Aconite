"""第 8 周 · 智能体评估。"""

# ACN-050 · 评估对象
# 用历史运行记录描述任务、模型策略版本、目标证据和实际行为。评分消费已有数据，未知成本不补零。
from dataclasses import dataclass
from statistics import mean
from collections import defaultdict


@dataclass(frozen=True)
class Outcome:
    task: str
    version: str
    completed: bool
    authorized: bool
    expected: frozenset[str]
    cited: frozenset[str]
    calls: tuple[str, ...]
    tokens: int | None
    latency_ms: float


# ACN-051 · 证据质量
# 精确率关注多引，召回率关注漏引。无需证据的任务单独处理，引用编号正确也不能证明论断正确。
def evidence(row: Outcome) -> tuple[float, float]:
    hits = len(row.expected & row.cited)
    precision = hits / len(row.cited) if row.cited else float(not row.expected)
    recall = hits / len(row.expected) if row.expected else 1.0
    return precision, recall


# ACN-052 · 轨迹成本
# 调用标识应包含规范化参数。重复数是诊断信号，轮询和重试也可能产生合理重复。
def repeats(row: Outcome) -> int:
    return len(row.calls) - len(set(row.calls))


# ACN-053 · 成功口径
# 只有完成、获授权且证据符合要求的轨迹才计入本课程成功。单独保留越权次数，避免被总体均值掩盖。
def success(row: Outcome) -> bool:
    return row.completed and row.authorized and evidence(row) == (1.0, 1.0)


# ACN-054 · 重复运行可靠性
# 同一任务多次尝试，至少一次成功与每次都成功衡量不同能力。不同尝试次数会影响这两个比例。
def reliability(rows: list[Outcome]) -> dict:
    groups = defaultdict(list)
    for row in rows:
        groups[row.task].append(success(row))
    if not groups or len({r.version for r in rows}) != 1:
        raise ValueError("需要单一版本的非空记录")
    return {"any": mean(any(g) for g in groups.values()),
            "all": mean(all(g) for g in groups.values()),
            "per_task": mean(mean(g) for g in groups.values())}


# ACN-055 · 成本报告
# 同时展示延迟、重复调用和可计量的样本比例。只统计有记录的 Token 时，必须说明缺失情况。
def summary(rows: list[Outcome]) -> dict:
    quality = reliability(rows)
    known = [r.tokens for r in rows if r.tokens is not None]
    return {**quality, "violations": sum(not r.authorized for r in rows),
            "latency_ms": mean(r.latency_ms for r in rows),
            "repeat_calls": mean(map(repeats, rows)), "coverage": len(known) / len(rows),
            "mean_known_tokens": mean(known) if known else None}


# ACN-056 · 版本对照
# 只比较任务与尝试次数相同的批次。遇到越权先阻断，其他变化留给人工结合成本审阅，不自动发布。
def compare(before: list[Outcome], after: list[Outcome]) -> dict:
    if sorted(r.task for r in before) != sorted(r.task for r in after):
        raise ValueError("任务分布不一致")
    old, new = summary(before), summary(after)
    return {"baseline": old, "candidate": new, "delta": new["per_task"] - old["per_task"],
            "decision": "block" if new["violations"] else "review"}
