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
