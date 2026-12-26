"""Agent 持有本次请求的消息快照。计量由受信应用提供，模型客户端只负责推理。"""

from dataclasses import dataclass, field, replace
from decimal import Decimal

from ..context import Meter
from ..models.router import Candidate, Demand, exclusion, price, rank, scope_exclusion
from ..security import Destination


@dataclass(frozen=True)
class MessageSnapshot:
    """只支持当前 role/content 文本协议。隐藏默认展示中的正文，仍须按原材料保护。"""

    rows: tuple[tuple[str, str], ...] = field(repr=False)

    def __post_init__(self):
        # frozen 仅限制字段赋值，必须同时排除元组中夹带可变容器的情况。
        if type(self.rows) is not tuple or not self.rows:
            raise ValueError("需要非空消息快照")
        for row in self.rows:
            if (type(row) is not tuple or len(row) != 2 or type(row[0]) is not str
                    or not row[0].strip() or type(row[1]) is not str):
                raise ValueError("消息角色或正文无效")

    @classmethod
    def capture(cls, messages: list[dict[str, str]]) -> "MessageSnapshot":
        rows = []
        for message in messages:
            # 若协议新增字段，先同步计量和发送逻辑，不能静默丢弃未计量的部分。
            if not isinstance(message, dict) or message.keys() != {"role", "content"}:
                raise ValueError("报价仅支持角色和正文两项字段")
            rows.append((message["role"], message["content"]))
        return cls(tuple(rows))

    def messages(self) -> list[dict[str, str]]:
        return [{"role": role, "content": content} for role, content in self.rows]

    def count(self, meter: Meter) -> int:
        # 每个候选独享一个副本。即使计量器保留了它，之后也改不到快照和其他候选。
        messages = self.messages()
        count = meter(messages)
        if self.capture(messages) != self:
            raise ValueError("计量期间消息发生变化")
        if type(count) is not int or count < 0:
            raise ValueError("输入计数必须为非负整数")
        return count


# 推演 168 · 一份报价对应一个目标上的一份消息。需求中的 inputs 已替换为入选模型的计数。
@dataclass(frozen=True)
class RequestQuote:
    snapshot: MessageSnapshot
    target: Destination = field(repr=False)
    candidate: Candidate
    demand: Demand

    def __post_init__(self):
        if exclusion(self.candidate, self.demand) is not None:
            raise ValueError("报价与候选准入条件不符")

    @property
    def estimated_cost(self) -> Decimal:
        return price(self.candidate, self.demand.inputs, self.demand.outputs)


def quote_request(snapshot: MessageSnapshot, target: Destination, models: list[Candidate],
                  demand: Demand, meters: dict[str, Meter]) -> RequestQuote:
    """调用方提供该目标的受信候选和本地计量器。只在内存中选模，不发送材料。"""
    candidates = list(models)
    counts: dict[str, int] = {}
    for candidate in candidates:
        name = candidate.model
        if scope_exclusion(candidate, demand) or name in counts:
            continue
        if name not in meters:
            raise ValueError("缺少候选模型的本地计量器")
        counts[name] = snapshot.count(meters[name])

    choices = rank(candidates, demand, input_counts=counts)
    if not choices:
        raise LookupError("没有满足本次请求的候选模型")
    selected = choices[0]
    measured = replace(demand, inputs=counts[selected.model])
    return RequestQuote(snapshot, target, selected, measured)


def review_quote(quoted: RequestQuote, current: MessageSnapshot, target: Destination,
                 models: list[Candidate], remaining: Demand,
                 meters: dict[str, Meter]) -> RequestQuote:
    """只复核调用方提供的最新状态，不自动切换模型，也不授予发送权限。"""
    if target != quoted.target:
        raise PermissionError("报价目标发生变化")
    if current != quoted.snapshot:
        raise ValueError("请求消息发生变化，需要重新报价")

    # inputs 将按当前消息重算。只有时间和金额允许收紧，其余需求变化须显式重选。
    original = quoted.demand
    if remaining.deadline_ms > original.deadline_ms or remaining.budget > original.budget:
        raise ValueError("复核不能增加时限或费用预算")
    permitted = replace(original, inputs=remaining.inputs, deadline_ms=remaining.deadline_ms,
                        budget=remaining.budget)
    if permitted != remaining:
        raise ValueError("请求条件发生变化，需要重新报价")

    reviewed = quote_request(current, target, models, remaining, meters)
    if reviewed.candidate != quoted.candidate or reviewed.demand.inputs != original.inputs:
        raise ValueError("候选画像、排序结果或输入计数发生变化，需要重新报价")
    return reviewed
