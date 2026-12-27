"""离线回放一次工具批次。时间是相对发出请求的毫秒数。"""

from dataclasses import dataclass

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


def settle(policy, calls, records):
    if policy.settle_receipts is None:
        raise ValueError("需要 LAB-240")
    outcomes = policy.settle_receipts(BATCH, calls, records, DEADLINE)
    if tuple(item.key for item in outcomes) != tuple(c.key for c in calls):
        raise ValueError("结果必须与请求一一对应且顺序一致")
    return outcomes


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "receipt-demo":
        return ("turn-7 requests=r2,r1 deadline=10ms",) + tuple(
            f"{r.at}ms {r.batch} {r.call.key}" for r in MAIL["receipt-late"])
    results = settle(policy, CALLS, MAIL[case])
    return tuple(f"{r.key} {r.state} {r.text or ''}".rstrip() for r in results)
