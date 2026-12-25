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
