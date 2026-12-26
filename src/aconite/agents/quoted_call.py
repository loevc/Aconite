"""带报价的单次模型调用。受信应用负责当前权限和目标配置，本模块不做自动回退。"""

from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from time import monotonic_ns

from ..context import Meter
from ..llm.client import LLMClient, LLMError
from ..llm.response import DoneReason, LLMResponse
from ..models.router import Candidate, Demand, price, settle
from ..security import Destination, SecurityEvent, guard
from ..telemetry import Trace, model_tags
from .generation import GenerationTruncated
from .quoting import MessageSnapshot, RequestQuote, review_quote


def complete_quoted(quoted: RequestQuote, client: LLMClient, *,
                    current: MessageSnapshot, target: Destination, models: list[Candidate],
                    remaining: Demand, meters: dict[str, Meter],
                    authorize: Callable[[RequestQuote], bool], trace: Trace,
                    events: list[SecurityEvent]) -> LLMResponse:
    """保留只返回响应的接口。需要核算摘要时直接选择 complete_quoted_with_usage。"""
    return complete_quoted_with_usage(
        quoted, client, current=current, target=target, models=models, remaining=remaining,
        meters=meters, authorize=authorize, trace=trace, events=events,
    ).reply


def complete_quoted_with_usage(
    quoted: RequestQuote, client: LLMClient, *,
    current: MessageSnapshot, target: Destination, models: list[Candidate],
    remaining: Demand, meters: dict[str, Meter],
    authorize: Callable[[RequestQuote], bool], trace: Trace, events: list[SecurityEvent],
) -> "QuotedResult":
    """仅显式调用时发起一次推理。调用方需独占客户端配置，并在授权时复核材料与当前任务。

    remaining.deadline_ms 是进入本函数时的余量。调用前的排队时间由上游扣除。
    迟到或明确截断时，异常保留用量摘要。此处不交付回答，也不在通信失败后重发。
    """
    started = monotonic_ns()

    def admit() -> tuple[RequestQuote, list[dict[str, str]]]:
        reviewed = review_quote(quoted, current, target, models, remaining, meters)
        if authorize(reviewed) is not True:
            raise PermissionError("当前任务未获准发送该请求")
        # 放在授权回调之后，避免回调期间的配置变更把材料交给另一目标。
        if reviewed.target.name != f"{client.host}:{client.port}" or client.model != reviewed.candidate.model:
            raise PermissionError("推理目标或模型与报价不符")
        messages = reviewed.snapshot.messages()
        # 复核与授权共用原来的时限。到达截止点已不能接受回答，等号也要拦截。
        elapsed_ms = (monotonic_ns() - started) / 1_000_000
        if reviewed.candidate.latency_ms >= reviewed.demand.deadline_ms - elapsed_ms:
            raise TimeoutError("复核与授权后剩余时限不足")
        # 复核允许收紧预算。响应核算必须沿用授权函数看到的那份报价。
        return reviewed, messages

    # 准入与推理分开记录。授权失败不产生 model 段，通信失败仍保留调用尝试。
    approved, approved_messages = guard(events, trace.id, "quoted_input", admit)
    with trace.span("model") as span:
        reply = client.complete(approved_messages)
        model_tags(span, reply)
        if reply.model_name != approved.candidate.model:
            raise LLMError("实际响应模型与已授权的报价不一致")

    # 模型段已完成，任务却可能到期。按入口时钟结算时间，避免遗漏复核与解析开销。
    # 保留对应本次调用的用量证据，阻止调用方沿正常返回路径使用迟到的正文。
    usage = reconcile_usage(approved, reply)
    if (monotonic_ns() - started) / 1_000_000 >= approved.demand.deadline_ms:
        # 同时触及两个限制时只抛一次，保留结束原因，避免上层为两个原因重复入账。
        raise LateQuotedReply(usage, reply.done_reason)
    if reply.done_reason is DoneReason.LENGTH:
        raise TruncatedQuotedReply(reply, usage)
    return QuotedResult(reply, usage)


class LimitStatus(Enum):
    """只描述输出预留与费用预算，不能单独决定回答是否允许交付。"""

    WITHIN = "within"
    EXCEEDED = "exceeded"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class UsageVariance:
    """正数表示超出报价用量或金额。输入比较本地估计，输出比较预留量。"""

    input_delta: int | None
    output_delta: int | None
    estimated_cost: Decimal
    settled_cost: Decimal | None
    budget: Decimal | None = None
    cost_floor: Decimal | None = None

    @property
    def output_exceeded(self) -> bool | None:
        return None if self.output_delta is None else self.output_delta > 0

    @property
    def budget_exceeded(self) -> bool | None:
        # 旧摘要可能没有保存授权额度。报价金额不能替代这个上限。
        if self.budget is None:
            return None
        if self.settled_cost is not None:
            return self.settled_cost > self.budget
        # 只知道下界时可以证明超支。下界未超过预算，仍不能保证总额合规。
        if self.cost_floor is not None and self.cost_floor > self.budget:
            return True
        return None

    @property
    def limit_status(self) -> LimitStatus:
        output, budget = self.output_exceeded, self.budget_exceeded
        # 任一确定超限都足以停止严格流程。只有两项证据齐全才能证明均在范围内。
        if output is True or budget is True:
            return LimitStatus.EXCEEDED
        if output is False and budget is False:
            return LimitStatus.WITHIN
        return LimitStatus.UNKNOWN

    @property
    def cost_delta(self) -> Decimal | None:
        if self.settled_cost is None:
            return None
        return self.settled_cost - self.estimated_cost


@dataclass(frozen=True)
class QuotedResult:
    """单次调用的响应和费用。默认展示省略正文，序列化时仍须显式筛选字段。"""

    reply: LLMResponse = field(repr=False)
    usage: UsageVariance


class LateQuotedReply(TimeoutError):
    """模型已响应且身份一致。调用者应先处理该特例，再处理普通超时。"""

    def __init__(self, usage: UsageVariance, done_reason: DoneReason = DoneReason.UNKNOWN) -> None:
        super().__init__("模型响应核对完成时已达到请求时限")
        self.usage = usage
        self.done_reason = done_reason


class TruncatedQuotedReply(GenerationTruncated):
    """保持通用循环的截断语义，同时让报价调用方能取得同一笔费用的核算依据。"""

    def __init__(self, reply: LLMResponse, usage: UsageVariance) -> None:
        super().__init__(reply)
        self.usage = usage


def reconcile_usage(quoted: RequestQuote, reply: LLMResponse) -> UsageVariance:
    """传入同一次调用复核后的报价与响应。模型名无法区分同一模型的并发请求。"""
    cost = settle(quoted.candidate, reply)
    floor = cost
    if floor is None:
        # 仅在计算下界时令缺失项贡献为零。settle 已核对身份和已知计数，费率非负。
        floor = price(
            quoted.candidate,
            0 if reply.input_tokens is None else reply.input_tokens,
            0 if reply.output_tokens is None else reply.output_tokens,
        )
    # 缺一项时保留另一项的差值。零计数有明确含义，不能按布尔值判断是否缺失。
    return UsageVariance(
        input_delta=None if reply.input_tokens is None else reply.input_tokens - quoted.demand.inputs,
        output_delta=None if reply.output_tokens is None else reply.output_tokens - quoted.demand.outputs,
        estimated_cost=quoted.estimated_cost,
        settled_cost=cost,
        budget=quoted.demand.budget,
        cost_floor=floor,
    )
