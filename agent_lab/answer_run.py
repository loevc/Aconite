"""引用问答综合演练。模型、工具回执和时钟均为离线脚本。"""

from dataclasses import dataclass, replace

from .citation_repair import GOOD, WRONG, run_repair
from .model_events import PAIR, approved_calls
from .repair_bench import PRICED, compare
from .runtime import Policies
from .tool_receipts import CALLS, LOG_CITE, MAIL, SLOW, STATUS_CITE, WINDOWS, Citation, Message
from .tool_receipts import pack, scripted_model, settle, wire


@dataclass(frozen=True)
class Limits:
    credits: int
    per_attempt: int
    remaining_ms: int
    attempt_ms: int
    render_ms: int


ROOM = Limits(6, 3, 90, 40, 10)
LIMITS = {
    "allowance-wide": ("sensitivity-wide", ROOM),
    "allowance-thin": ("sensitivity-thin", ROOM),
    "allowance-short": ("sensitivity-wide", replace(ROOM, remaining_ms=89)),
    "allowance-low": ("sensitivity-wide", replace(ROOM, credits=2)),
    "allowance-stop": ("sensitivity-wide", replace(ROOM, remaining_ms=9)),
}
CASES = {key: (246, 247, 248, 249) for key in LIMITS}
CASES["allowance-demo"] = ()


@dataclass(frozen=True)
class Delivery:
    coverage: str
    items: tuple[tuple[str, str], ...]


ALL = frozenset(("r2", "r1"))
ONLY_STATUS = frozenset(("r1",))
RUNS = {
    "answer-complete": ("allowance-wide", "window-full", ALL),
    "answer-fallback": ("allowance-thin", "window-full", ALL),
    "answer-revoke": ("allowance-wide", "window-full", ONLY_STATUS),
    "answer-local": ("allowance-low", "window-full", ONLY_STATUS),
    "answer-small": ("allowance-wide", "window-small", ALL),
    "answer-conflict": ("allowance-wide", "window-clash", ALL),
    "answer-none": ("allowance-wide", "window-full", frozenset()),
    "answer-deadline": ("allowance-stop", "window-full", ALL),
}
CASES.update({key: tuple(range(237, 251)) for key in RUNS})
CASES["answer-demo"] = ()
FIRST_LOG = {"window-full": LOG_CITE, "window-small": GOOD[0], "window-clash": Citation("r2", "conflict")}
LABELS = {"omitted": "正文未提供", "timeout": "未按时返回", "conflict": "回执冲突"}


def render(plan, messages, accepted, allowed):
    labels = {"full": "完整", "partial": "部分", "none": "无可交付正文"}
    if not isinstance(plan, Delivery) or plan.coverage not in labels:
        raise ValueError("交付计划无效")
    visible = tuple(m for m in messages if m.key in allowed)
    if tuple(key for key, _ in plan.items) != tuple(m.key for m in visible):
        raise ValueError("交付编号越权、遗漏或乱序")
    citations = {c.key: c for c in accepted or ()}
    lines = [labels[plan.coverage]]
    for (_, mode), message in zip(plan.items, visible):
        if mode == "quote" and message.state == "ok" and message.key in citations:
            cite = citations[message.key]
            if (cite.state != "ok" or type(cite.start) is not int or cite.start < 0 or not cite.quote
                    or not message.text.startswith(cite.quote, cite.start)):
                raise ValueError("交付引用无法定位")
            body = f"引用「{cite.quote}」"
        elif mode == "raw" and accepted is None and message.state == "ok":
            body = f"工具原文「{message.text}」"
        elif mode == message.state and mode in LABELS:
            body = LABELS[mode]
        else:
            raise ValueError("交付方式与可见证据不符")
        lines.append(f"{message.key} {body}")
    return tuple(lines)


def answer(policy, scenario, window, allowed):
    if policy.delivery_plan is None:
        raise ValueError("需要 LAB-250")
    calls = approved_calls(policy, PAIR, 3)
    if calls != CALLS:
        raise ValueError("回执不属于当前批次")
    mailbox, limit = WINDOWS[window]
    messages = pack(policy, settle(policy, calls, MAIL[mailbox]), limit)
    draft = scripted_model(wire(messages), ())
    count = allowance(policy, scenario)
    if count is None:
        return ("deadline",)
    scripts = ((FIRST_LOG[window], WRONG), (STATUS_CITE,))
    revision = run_repair(policy, messages, draft, count, scripts)
    states = tuple((m.key, m.state) for m in messages)
    plan = policy.delivery_plan(states, revision.accepted is not None, allowed)
    return (f"window={len(wire(messages))} revisions={revision.used}/{count}", *revision.trace,
            *render(plan, messages, revision.accepted, allowed))


def allowance(policy, scenario):
    if policy.repair_sensitivity is None or policy.repair_allowance is None:
        raise ValueError("需要 LAB-248 和 LAB-249")
    source, limits = LIMITS[scenario]
    baseline, candidate, price = PRICED[source]
    effect = compare(policy, baseline, candidate)
    evidence = policy.repair_sensitivity(effect.tickets, price)
    count = policy.repair_allowance(evidence, limits)
    if count is not None and (
        type(count) is not int or count not in (0, 1, 2)
        or count * limits.per_attempt > limits.credits
        or count * limits.attempt_ms + limits.render_ms > limits.remaining_ms
        or (count == 2 and not evidence.robust)
    ):
        raise ValueError("修订额度超出已评测范围或现场资源")
    return count


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "answer-demo":
        messages = (Message("r2", "ok", SLOW.text), Message("r1", "ok", STATUS_CITE.quote))
        return ("预录终态 A · 两项均获准", *render(Delivery("full", (("r2", "quote"), ("r1", "quote"))),
                                               messages, (LOG_CITE, STATUS_CITE), ALL),
                "预录终态 B · 交付前撤销日志", *render(Delivery("partial", (("r1", "quote"),)),
                                                 messages, (LOG_CITE, STATUS_CITE), ONLY_STATUS))
    if case in RUNS:
        return answer(policy, *RUNS[case])
    if case == "allowance-demo":
        return ("剩余 90 ms，最终答复预留 10 ms，每次修订最多 40 ms。",
                "可用 6 点，每次修订 3 点。评测比较过一次和两次修订。")
    count = allowance(policy, case)
    return ("deadline" if count is None else f"max_revisions={count}",)
