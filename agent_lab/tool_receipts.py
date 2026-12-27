"""离线回放一次工具批次。时间是相对发出请求的毫秒数。"""

from dataclasses import dataclass
import json

from .model_events import ANSWERS, LOG, STATUS, Call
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


def play(policy: Policies, case: str) -> tuple[str, ...]:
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
