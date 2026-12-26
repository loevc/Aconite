"""第 19 周 · 模型路由与费用。"""

# ACN-127 · 候选模型
# 按任务和模型版本保存质量、延迟与价格。路由使用目标任务上的评估数据，不能由参数量直接推断工具调用准确率。
from dataclasses import dataclass, replace
from decimal import Decimal
from math import isfinite


def _valid_amount(value: Decimal | int) -> bool:
    # 先判断有限性，再比较大小，避免把 NaN 送入 Decimal 的有序比较。
    if type(value) is int:
        return value >= 0
    return isinstance(value, Decimal) and value.is_finite() and value >= 0


def _valid_count(value: int) -> bool:
    return type(value) is int and value >= 0


@dataclass(frozen=True)
class Candidate:
    model: str
    task: str
    context: int
    quality: float
    latency_ms: float
    input_per_million: Decimal
    output_per_million: Decimal
    local: bool
    available: bool = True

    def __post_init__(self):
        if (not 0 <= self.quality <= 1 or not isfinite(self.latency_ms) or self.latency_ms < 0
                or not _valid_count(self.context)
                or not _valid_amount(self.input_per_million) or not _valid_amount(self.output_per_million)):
            raise ValueError("模型画像无效")


# ACN-128 · 请求约束
# 把隐私、本次允许的价格和最小质量作为硬约束。输入应包含工具和模板，输出按允许的最大长度预留。
@dataclass(frozen=True)
class Demand:
    task: str
    inputs: int
    outputs: int
    quality: float
    deadline_ms: float
    budget: Decimal
    local_only: bool = True

    def __post_init__(self):
        if (not _valid_count(self.inputs) or not _valid_count(self.outputs) or self.outputs == 0
                or not 0 <= self.quality <= 1 or not isfinite(self.deadline_ms)
                or self.deadline_ms <= 0 or not _valid_amount(self.budget)):
            raise ValueError("路由请求越界")


# ACN-129 · 费用预估
# 输入和输出可能独立计价。统一按每百万 Token 的同币种价格估算，真实费用还可能涉及缓存折扣和计费粒度。
def price(c: Candidate, inputs: int, outputs: int) -> Decimal:
    if not _valid_count(inputs) or not _valid_count(outputs):
        raise ValueError("用量必须为非负整数")
    return (Decimal(inputs) * c.input_per_million + Decimal(outputs) * c.output_per_million) / 1_000_000


# ACN-130 · 解释拒绝
# 先过滤无权接收数据的后端，再考虑窗口、质量和成本。保留原因便于解释为什么没有可用模型。
def exclusion(c: Candidate, d: Demand) -> str | None:
    if d.local_only and not c.local:
        return "privacy"
    if c.task != d.task or not c.available:
        return "unavailable"
    if c.context < d.inputs + d.outputs:
        return "context"
    # 循环在到达截止点时已停止接受回答。费用上限仍可用尽，两个端点含义不同。
    if c.quality < d.quality or c.latency_ms >= d.deadline_ms:
        return "service_level"
    if price(c, d.inputs, d.outputs) > d.budget:
        return "budget"
    return None


# ACN-131 · 确定性排序
# 合格集合内先比较预估费用，再比较延迟和质量。名称打破平局，减少配置遍历顺序带来的抖动。
def rank(models: list[Candidate], d: Demand) -> list[Candidate]:
    return sorted((c for c in models if exclusion(c, d) is None),
                  key=lambda c: (price(c, d.inputs, d.outputs), c.latency_ms, -c.quality, c.model))


# ACN-132 · 有界回退
# 仅在明确可重试的推理失败后重选。时间和预算必须扣除已经发生的开销，无法确认费用时先停止。
def fallback(models: list[Candidate], d: Demand, tried: set[str],
             spent: Decimal | None, elapsed_ms: float) -> Candidate:
    if spent is None:
        raise ValueError("回退前需要确认已发生的费用")
    if not _valid_amount(spent) or not isfinite(elapsed_ms) or elapsed_ms < 0:
        raise ValueError("无效扣减")
    remaining = replace(d, deadline_ms=d.deadline_ms - elapsed_ms, budget=d.budget - spent)
    for c in rank(models, remaining):
        if c.model not in tried:
            return c
    raise LookupError("无可用后备模型")


# ACN-133 · 实际费用
# 使用服务端返回值结算，缺失统计不等同于免费。模型名称不匹配时不能沿用之前的价目表。
def settle(c: Candidate, response) -> Decimal | None:
    if response.model_name != c.model:
        raise ValueError("实际模型与路由不一致")
    if response.input_tokens is None or response.output_tokens is None:
        return None
    return price(c, response.input_tokens, response.output_tokens)
