"""使用虚构的模型目录和固定样本演练路由。"""

from dataclasses import dataclass

from src.aconite.llm.response import DoneReason, LLMResponse

from .runtime import Event, Policies, run

CASES = {"model-short": (76,), "model-long": (76,)}
LIMITS = {"model-fast": (220, 80), "model-cheap": (120, 80), "model-tight": (120, 79)}
CASES.update({case: (76, 77) for case in LIMITS})
BILLS = {"bill-pending": (), "bill-late": (("r1", 175), ("r1", 175))}
CASES.update({case: (76, 77, 78) for case in BILLS})
# 首次请求实际耗时、是否已向用户展示部分输出、对账样本
FAILOVERS = {
    "switch-ok": (60, False, "bill-late"),
    "switch-held": (60, False, "bill-pending"),
    "switch-late": (61, False, "bill-late"),
    "switch-visible": (60, True, "bill-late"),
}
CASES.update({case: (76, 77, 78, 79) for case in FAILOVERS})
DELIVERIES = ("reply-duplicate", "reply-stale", "reply-conflict", "reply-cut")
CASES.update({case: (1, 42, 76, 77, 78, 79, 80) for case in DELIVERIES})
REPEATS = ("again-done", "again-unknown", "again-changed")
CASES.update({case: CASES["reply-duplicate"] + (81,) for case in REPEATS})
DELIVERIES += REPEATS
FAILOVERS.update({case: FAILOVERS["switch-ok"] for case in DELIVERIES})
BILLS.update({name: BILLS[source] for name, (_, _, source) in FAILOVERS.items()})
LIMITS.update({name: (300, 140) for name in BILLS})


@dataclass(frozen=True)
class Balance:
    spent: int
    held: int
    available: int


def account(policy, budget, reservations, receipts):
    if policy.balance is None:
        raise ValueError("需要 LAB-78")
    result = policy.balance(budget, reservations.copy(), receipts)
    if not isinstance(result, Balance):
        raise ValueError("需要预算快照")
    parts = (result.spent, result.held, result.available)
    if any(type(n) is not int or n < 0 for n in parts) or sum(parts) != budget:
        raise ValueError("预算不守恒")
    return result


@dataclass(frozen=True)
class Quote:
    name: str
    points: int
    ms: int


# 每个输入 token 点数、每个输出 token 点数、预计响应毫秒数
RATES = {"swift": (2, 3, 30), "steady": (1, 2, 80)}


def shortlist(policy, names, tokens, budget, remaining):
    if policy.shortlist is None:
        raise ValueError("需要 LAB-77")
    quotes = tuple(Quote(name, tokens * RATES[name][0] + 20 * RATES[name][1], RATES[name][2])
                   for name in names)
    ranked = policy.shortlist(quotes, budget, remaining)
    by_name = {q.name: q for q in quotes}
    if not isinstance(ranked, tuple) or any(type(n) is not str or n not in by_name for n in ranked):
        raise ValueError("模型超出候选范围")
    if len(set(ranked)) != len(ranked):
        raise ValueError("重复报价")
    if any(by_name[n].points > budget or by_name[n].ms > remaining for n in ranked):
        raise ValueError("报价超限")
    return tuple(by_name[n] for n in ranked)


@dataclass(frozen=True)
class Model:
    name: str
    features: frozenset[str]
    context: int
    max_output: int


TOOLS = frozenset({"json", "tools"})
MODELS = (
    Model("plain", frozenset({"json"}), 512, 128),
    Model("swift", TOOLS, 100, 32),
    Model("steady", TOOLS, 256, 64),
)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.eligible is None:
        raise ValueError("需要 LAB-76")
    tokens = 81 if case == "model-long" else 80
    names = policy.eligible(MODELS, TOOLS, tokens, 20)
    catalog = {m.name: m for m in MODELS}
    if not isinstance(names, tuple) or any(type(n) is not str or n not in catalog for n in names):
        raise ValueError("需要目录中的模型名称元组")
    if len(set(names)) != len(names):
        raise ValueError("重复模型")
    for name in names:
        model = catalog[name]
        if not TOOLS <= model.features or model.context < tokens + 20 or model.max_output < 20:
            raise ValueError("模型无法承载请求")
    trace = (f"input={tokens} reserve=20", "eligible=" + ",".join(names))
    if case in LIMITS:
        budget, remaining = LIMITS[case]
        ranked = shortlist(policy, names, tokens, budget, remaining)
        trace += (f"budget={budget} ms={remaining}", "ranked=" + ",".join(q.name for q in ranked))
        if case in BILLS:
            if not ranked:
                return trace + ("no route",)
            first = ranked[0]
            funds = account(policy, budget, {"r1": first.points}, BILLS[case])
            trace += (f"{first.name} timeout", f"spent={funds.spent} held={funds.held} available={funds.available}")
            if case in FAILOVERS:
                elapsed, visible, _ = FAILOVERS[case]
                remaining = max(0, remaining - elapsed)
                fresh = shortlist(policy, names, tokens, funds.available, remaining)
                trace += (f"left_ms={remaining} visible={visible}",)
                trace += failover(policy, first, fresh, visible, budget, BILLS[case], case)
    return trace


def failover(policy, first, fresh, visible, budget, receipts, case):
    if policy.reroute is None:
        raise ValueError("需要 LAB-79")
    choices = tuple(q.name for q in fresh)
    name = policy.reroute("timeout", visible, (first.name,), choices)
    if name is None:
        return ("retry=none",)
    if visible or name == first.name or name not in choices:
        raise ValueError("不允许切换到该模型")
    backup = next(q for q in fresh if q.name == name)
    reservations = {"r1": first.points, "r2": backup.points}
    # 离线模拟第二次生成，80 个输入 token，10 个输出 token。
    in_rate, out_rate, _ = RATES[name]
    bills = receipts + (("r2", 80 * in_rate + 10 * out_rate),)
    final = account(policy, budget, reservations, bills)
    trace = (f"retry={name}", f"spent={final.spent} held={final.held} available={final.available}")
    if case in DELIVERIES:
        trace += deliver(policy, case, first.name, name)
    return trace


@dataclass(frozen=True)
class Delivery:
    request: str
    reply: LLMResponse


@dataclass(frozen=True)
class Dispatch:
    request: str
    tool: str
    observation: Event | None = None


def deliver(policy, case, original, backup):
    if policy.winner is None or policy.accept is None or policy.decode is None:
        raise ValueError("需要 LAB-80、LAB-42 和 LAB-01")
    late = Delivery("r1", LLMResponse(original, '{"tool":"disk"}', done_reason=DoneReason.STOP))
    current = Delivery("r2", LLMResponse(backup, '{"tool":"logs"}', done_reason=DoneReason.STOP))
    other = Delivery("r2", LLMResponse(backup, '{"tool":"status"}', done_reason=DoneReason.STOP))
    cut = Delivery("r2", LLMResponse(backup, '{"tool":"logs"}', done_reason=DoneReason.LENGTH))
    if case in REPEATS:
        if policy.redelivery is None:
            raise ValueError("需要 LAB-81")
        records = {}
        second = other if case == "again-changed" else current
        first = process_batch(policy, (late, current), backup, records, case == "again-unknown")
        return first + process_batch(policy, (second,), backup, records)
    batch = {
        "reply-duplicate": (late, current, current),
        "reply-stale": (late,),
        "reply-conflict": (current, late, other),
        "reply-cut": (late, cut),
    }[case]
    return process_batch(policy, batch, backup)


def process_batch(policy, batch, backup, records=None, lose_result=False):
    try:
        index = policy.winner(batch, "r2")
    except ValueError:
        return ("reply=conflict",)
    if index is None:
        return ("reply=missing",)
    if type(index) is not int or not 0 <= index < len(batch) or batch[index].request != "r2":
        raise ValueError("无效的响应位置")
    reply = batch[index].reply
    if any(item.request == "r2" and item.reply != reply for item in batch):
        raise ValueError("冲突响应不得执行")
    try:
        raw = policy.accept(reply, backup)
    except ValueError:
        return ("reply=rejected",)
    request = batch[index].request
    outcome = []

    def reserve(tool, step):
        previous = records.get(request)
        decision = policy.redelivery(tuple(records.values()), request, tool)
        if decision == "dispatch" and previous is None:
            records[request] = Dispatch(request, tool)
            return True
        if decision == "reuse" and previous and previous.tool == tool and previous.observation:
            outcome.append(f"cached={previous.observation.value}")
        elif decision in ("reconcile", "conflict"):
            outcome.append(decision)
        else:
            raise ValueError("无效的重投决策")
        return False

    state = run(policy, decide=lambda _: raw, limit=1, guard=reserve if records is not None else None)
    if records is not None and state.events:
        event = state.events[0]
        if not lose_result:
            records[request] = Dispatch(request, event.tool, event)
        outcome.append("result=unknown" if lose_result else f"saved={event.value}")
    return (f"reply={request} index={index}", "tools=" + ",".join(state.attempts),
            outcome[0] if outcome else state.result)
