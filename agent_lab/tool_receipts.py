"""离线回放一次工具批次。时间是相对发出请求的毫秒数。"""

from dataclasses import dataclass
import json

from .model_events import ANSWERS, LOG, PAIR, STATUS, Call, approved_calls
from .runtime import Policies


@dataclass(frozen=True)
class Receipt:
    batch: str
    call: Call
    at: int
    text: str


@dataclass(frozen=True)
class Outcome:
    key: str
    state: str
    text: str | None = None


CALLS = (Call("r2", LOG), Call("r1", STATUS))
BATCH = "turn-7"
DEADLINE = 10
SLOW = Receipt(BATCH, CALLS[0], 10, ANSWERS[LOG])
FAST = Receipt(BATCH, CALLS[1], 3, ANSWERS[STATUS])
LATE = Receipt(BATCH, CALLS[0], 11, "迟到的日志")
OLD = Receipt("turn-6", CALLS[0], 1, "上一轮的日志")
CLASH = Receipt(BATCH, CALLS[0], 9, "另一份日志")
MAIL = {
    "receipt-order": (FAST, SLOW),
    "receipt-repeat": (FAST, FAST, SLOW, LATE),
    "receipt-late": (OLD, FAST, LATE),
    "receipt-conflict": (SLOW, FAST, CLASH),
    "receipt-empty": (),
}
CASES = {name: (240,) for name in MAIL}
CASES["receipt-demo"] = ()


@dataclass(frozen=True)
class Message:
    key: str
    state: str
    text: str | None = None


def wire(messages):
    rows = [{"role": "tool", "call": m.key, "state": m.state, "text": m.text} for m in messages]
    return json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


MINIMAL = (Message("r2", "omitted"), Message("r1", "omitted"))
STATUS_ONLY = (MINIMAL[0], Message("r1", "ok", FAST.text))
WINDOWS = {
    "window-full": ("receipt-order", 512),
    "window-small": ("receipt-order", len(wire(STATUS_ONLY))),
    "window-floor": ("receipt-order", len(wire(MINIMAL))),
    "window-short": ("receipt-order", len(wire(MINIMAL)) - 1),
    "window-clash": ("receipt-conflict", 512),
}
CASES.update({name: (240, 241) for name in WINDOWS})
CASES["window-demo"] = ()


@dataclass(frozen=True)
class Citation:
    key: str
    state: str
    start: int | None = None
    quote: str | None = None


STATUS_CITE = Citation("r1", "ok", 0, FAST.text)
LOG_CITE = Citation("r2", "ok", 2, "连接超时")
DIGESTS = {
    "digest-ok": ("window-full", (STATUS_CITE, LOG_CITE)),
    "digest-small": ("window-small", (Citation("r2", "omitted"), STATUS_CITE)),
    "digest-guess": ("window-small", (LOG_CITE, STATUS_CITE)),
    "digest-offset": ("window-full", (Citation("r2", "ok", 6, "连接超时"), STATUS_CITE)),
    "digest-clash": ("window-clash", (STATUS_CITE, Citation("r2", "conflict"))),
    "digest-missing": ("window-full", (STATUS_CITE,)),
}
CASES.update({name: (237, 238, 239, 240, 241, 242) for name in DIGESTS})
CASES["digest-demo"] = ()


def settle(policy, calls, records):
    if policy.settle_receipts is None:
        raise ValueError("需要 LAB-240")
    outcomes = policy.settle_receipts(BATCH, calls, records, DEADLINE)
    if tuple(item.key for item in outcomes) != tuple(c.key for c in calls):
        raise ValueError("结果必须与请求一一对应且顺序一致")
    return outcomes


def pack(policy, outcomes, limit):
    if policy.pack_receipts is None:
        raise ValueError("需要 LAB-241")
    messages = policy.pack_receipts(outcomes, limit)
    if not isinstance(messages, tuple) or len(messages) != len(outcomes):
        raise ValueError("工具消息数量不符")
    for m, r in zip(messages, outcomes):
        if r.state not in ("ok", "timeout", "conflict") or (r.state == "ok") != isinstance(r.text, str):
            raise ValueError("工具结算状态无效")
        if r.state != "ok" and r.text is not None:
            raise ValueError("失败结果不能带正文")
        if m != Message(r.key, r.state, r.text) and not (r.state == "ok" and m == Message(r.key, "omitted")):
            raise ValueError("工具消息与原始结果不符")
    if len(wire(messages)) > limit:
        raise ValueError("工具消息超出窗口")
    return messages


def scripted_model(payload, draft):
    # 用预录输出模拟模型，即使消息里没有足够证据，它也可能给出看似正确的引用。
    if not json.loads(payload):
        raise ValueError("缺少工具消息")
    return draft


def digest(policy, source, draft):
    if policy.verify_digest is None:
        raise ValueError("需要 LAB-242")
    calls = approved_calls(policy, PAIR, 3)
    if calls != CALLS:
        raise ValueError("预录回执与批准的批次不匹配")
    mailbox, limit = WINDOWS[source]
    messages = pack(policy, settle(policy, calls, MAIL[mailbox]), limit)
    proposed = scripted_model(wire(messages), draft)
    accepted = policy.verify_digest(messages, proposed)
    if accepted is None:
        return ("拒绝草稿，未发布引用",)
    if tuple(c.key for c in accepted) != tuple(m.key for m in messages) or set(accepted) != set(proposed):
        raise ValueError("不能增删或改写引用")
    lines = []
    for m, c in zip(messages, accepted):
        if c.state != m.state or (c.quote is not None and (m.text is None or c.quote not in m.text)):
            raise ValueError("原文不在模型可见窗口内")
        lines.append(f"{c.key} {c.state}" if c.quote is None else f"{c.key} [{c.start}] {c.quote}")
    return tuple(lines)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "digest-demo":
        return (wire(STATUS_ONLY).decode(), f"模型声称 r2 从索引 2 开始的原文是「{LOG_CITE.quote}」。")
    if case in DIGESTS:
        return digest(policy, *DIGESTS[case])
    if case == "window-demo":
        return tuple(f"{len(wire(items))} bytes {wire(items).decode()}" for items in (MINIMAL, STATUS_ONLY))
    if case in WINDOWS:
        source, limit = WINDOWS[case]
        messages = pack(policy, settle(policy, CALLS, MAIL[source]), limit)
        return (f"bytes={len(wire(messages))}/{limit}", wire(messages).decode())
    if case == "receipt-demo":
        return ("turn-7 requests=r2,r1 deadline=10ms",) + tuple(
            f"{r.at}ms {r.batch} {r.call.key}" for r in MAIL["receipt-late"])
    results = settle(policy, CALLS, MAIL[case])
    return tuple(f"{r.key} {r.state} {r.text or ''}".rstrip() for r in results)
