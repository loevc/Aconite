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
        if (not self.model.strip() or not 0 <= self.quality <= 1
                or not isfinite(self.latency_ms) or self.latency_ms < 0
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
def _quote(c: Candidate, d: Demand, input_counts: dict[str, int] | None) -> Decimal | str:
    """合格时返回本次排序使用的金额，否则返回首个不合格原因。零报价仍然有效。"""
    # 与 Agent 计量前共享同一组范围判断，直接传入计数表的调用方也必须经过过滤。
    if reason := scope_exclusion(c, d):
        return reason

    # 先过滤不适用的目标，避免为它们要求材料计量。不能用另一模型的长度补缺。
    if input_counts is not None:
        if c.model not in input_counts:
            raise ValueError("缺少候选模型的输入计数")
        d = replace(d, inputs=input_counts[c.model])
    if c.context < d.inputs + d.outputs:
        return "context"
    # 循环在到达截止点时已停止接受回答。费用上限仍可用尽，两个端点含义不同。
    if c.quality < d.quality or c.latency_ms >= d.deadline_ms:
        return "service_level"
    amount = price(c, d.inputs, d.outputs)
    return "budget" if amount > d.budget else amount


def exclusion(c: Candidate, d: Demand, *, input_counts: dict[str, int] | None = None) -> str | None:
    result = _quote(c, d, input_counts)
    return result if isinstance(result, str) else None


# ACN-131 · 确定性排序
# 合格集合内先比较预估费用，再比较延迟和质量。名称打破平局，减少配置遍历顺序带来的抖动。
def rank(models: list[Candidate], d: Demand, *,
         input_counts: dict[str, int] | None = None) -> list[Candidate]:
    """可按模型提供当前完整消息的输入计数。启用后不能用统一长度补缺。"""
    # settle 和 tried 都按名称认模型。若合格画像互相矛盾，靠输入顺序选价目表会改变结算。
    eligible: dict[str, tuple[Candidate, Decimal]] = {}
    for c in models:
        quote = _quote(c, d, input_counts)
        if isinstance(quote, str):
            continue
        if c.model in eligible and eligible[c.model][0] != c:
            raise ValueError("同一模型存在冲突的合格画像")
        eligible[c.model] = (c, quote)

    def order(item: tuple[Candidate, Decimal]):
        candidate, quote = item
        return quote, candidate.latency_ms, -candidate.quality, candidate.model

    return [candidate for candidate, _ in sorted(eligible.values(), key=order)]


# ACN-132 · 有界回退
# 仅在明确可重试的推理失败后重选。时间和预算必须扣除已经发生的开销，无法确认费用时先停止。
def fallback(models: list[Candidate], d: Demand, tried: set[str],
             spent: Decimal | None, elapsed_ms: float, *,
             input_counts: dict[str, int] | None = None) -> Candidate:
    if spent is None:
        raise ValueError("回退前需要确认已发生的费用")
    if not _valid_amount(spent) or not isfinite(elapsed_ms) or elapsed_ms < 0:
        raise ValueError("无效扣减")
    remaining = replace(d, deadline_ms=d.deadline_ms - elapsed_ms, budget=d.budget - spent)
    choices = rank([c for c in models if c.model not in tried], remaining, input_counts=input_counts)
    if not choices:
        raise LookupError("无可用后备模型")
    return choices[0]


# ACN-133 · 实际费用
# 使用服务端返回值结算，缺失统计不等同于免费。模型名称不匹配时不能沿用之前的价目表。
def settle(c: Candidate, response) -> Decimal | None:
    if response.model_name != c.model:
        raise ValueError("实际模型与路由不一致")
    # 即使无法完整结算，调用方仍可能用已知的一侧解释偏差。先验证，再判断缺失。
    for count in (response.input_tokens, response.output_tokens):
        if count is not None and not _valid_count(count):
            raise ValueError("用量必须为非负整数")
    if response.input_tokens is None or response.output_tokens is None:
        return None
    return price(c, response.input_tokens, response.output_tokens)


# 推演 164 · 一条记录只表示本次失败。保留当时的候选快照，不用最新配置重算历史支出。
@dataclass(frozen=True)
class FailedAttempt:
    candidate: Candidate
    spent: Decimal | None
    retryable: bool


def fallback_from_history(models: list[Candidate], original: Demand,
                          failures: tuple[FailedAttempt, ...], *,
                          elapsed_ms: float, inputs: int | dict[str, int]) -> Candidate:
    """仅为同一次串行执行重选。传原始总预算、完整失败历史和本次重组后的总输入量。

    elapsed_ms 从原始需求开始计时，含排队与重组时间。每条 spent 只覆盖一笔，
    由受信调用方确认费用及重试资格。这里不发送请求，也不修改历史。
    """
    if not failures:
        raise ValueError("回退需要至少一次失败记录")
    tried = set()
    spent = Decimal(0)
    for attempt in failures:
        candidate = attempt.candidate
        if candidate.task != original.task or (original.local_only and not candidate.local):
            raise ValueError("失败记录与原始路由范围不符")
        if not candidate.model.strip() or candidate.model in tried:
            raise ValueError("失败记录缺少模型名或重复使用同一模型")
        if attempt.retryable is not True:
            raise ValueError("失败未明确允许重试")
        if attempt.spent is None or not _valid_amount(attempt.spent):
            raise ValueError("每次失败都需要已确认的有效费用")
        tried.add(candidate.model)
        spent += attempt.spent

    # 仅替换发送内容的长度。原期限和预算仍是总量，由 fallback 一次性扣减。
    if isinstance(inputs, dict):
        return fallback(models, original, tried, spent, elapsed_ms, input_counts=inputs)
    request = replace(original, inputs=inputs)
    return fallback(models, request, tried, spent, elapsed_ms)


def scope_exclusion(c: Candidate, d: Demand) -> str | None:
    """只检查不依赖消息长度的路由范围。目标与材料授权仍由受信应用负责。"""
    if d.local_only and not c.local:
        return "privacy"
    if c.task != d.task or not c.available:
        return "unavailable"
    return None
