"""离线排演用户改口与工具回包交错到达。"""

from dataclasses import dataclass

from .clarify import Option
from .runtime import Policies
from .scope_history import HISTORIES, LOG, STATUS, grants


@dataclass(frozen=True)
class Request:
    key: str
    source: Option
    sent: int


@dataclass(frozen=True)
class Actions:
    keep: tuple[str, ...]
    cancel: tuple[str, ...]
    drain: tuple[str, ...]


OLD = Request("log-1", LOG, 1)
HEALTH = Request("status-1", STATUS, 1)
NEW = Request("log-3", LOG, 3)
PAIR = (OLD, HEALTH)
FLIGHTS = {
    "flight-stable": ("grant-stable", PAIR, ()),
    "flight-narrow": ("grant-narrow", PAIR, ()),
    "flight-repeat": ("grant-narrow", PAIR, (OLD.key,)),
    "flight-back": ("grant-back", PAIR + (NEW,), (OLD.key,)),
    "flight-missed": ("grant-back", PAIR + (NEW,), ()),
}
CASES = {name: (231, 234) for name in FLIGHTS}
CASES["flight-demo"] = ()


@dataclass(frozen=True)
class Part:
    key: str
    index: int
    last: bool
    data: bytes


@dataclass(frozen=True)
class Response:
    state: str
    text: str | None = None


LATE = Part(OLD.key, 0, True, b"obsolete")
PAYLOAD = "连接超时".encode()
HEAD = Part(NEW.key, 0, False, PAYLOAD[:4])
TAIL = Part(NEW.key, 1, True, PAYLOAD[4:])
PACKETS = {
    "parts-late": (LATE, TAIL, HEAD, HEAD),
    "parts-gap": (LATE, TAIL),
    "parts-clash": (HEAD, TAIL, Part(NEW.key, 0, False, b"different")),
    "parts-limit": (Part(NEW.key, 0, True, b"x" * 13),),
    "parts-foreign": (LATE, Part("unknown", 0, True, b"foreign")),
}
CASES.update({name: (231, 234, 235) for name in PACKETS})


def classify(policy, requests, active, cancelled):
    if policy.flight_actions is None:
        raise ValueError("需要 LAB-234")
    result = policy.flight_actions(requests, active.copy(), frozenset(cancelled))
    ids = result.keep + result.cancel + result.drain
    if len(ids) != len(requests) or set(ids) != {r.key for r in requests}:
        raise ValueError("请求分组重复或遗漏")
    if set(result.keep + result.cancel).intersection(cancelled):
        raise ValueError("已取消的请求不能复活或重复取消")
    return result


def collect(policy, requests, active, groups, parts):
    if policy.join_response is None:
        raise ValueError("需要 LAB-235")
    results = {}
    for request in requests:
        if request.key not in groups.keep:
            continue
        if request.source not in active or request.sent < active[request.source]:
            raise ValueError("不可读取过期请求")
        selected = tuple(p for p in parts if p.key == request.key)
        response = policy.join_response(selected, 12)
        if not isinstance(response, Response) or response.state not in ("ready", "pending", "invalid"):
            raise ValueError("未知回包状态")
        if response.state == "ready":
            if not isinstance(response.text, str) or len(response.text.encode()) > 12:
                raise ValueError("响应正文无效")
        elif response.text is not None:
            raise ValueError("未完成响应不能带正文")
        results[request.key] = response
    return results


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in PACKETS:
        active = grants(policy, HISTORIES["grant-back"])
        groups = classify(policy, (OLD, NEW), active, (OLD.key,))
        results = collect(policy, (OLD, NEW), active, groups, PACKETS[case])
        return tuple(f"{key} {r.state} {r.text or ''}".rstrip() for key, r in results.items())
    if case == "flight-demo":
        return ("第 1 轮发出 log-1 和 status-1。", "第 2 轮用户撤销日志授权，取消通知尚未确认。",
                "第 3 轮用户再次授权，发出 log-3。此时 log-1 的响应才到达。")
    history, requests, cancelled = FLIGHTS[case]
    groups = classify(policy, requests, grants(policy, HISTORIES[history]), cancelled)
    return tuple(f"{label}={','.join(getattr(groups, label)) or '-'}" for label in ("keep", "cancel", "drain"))
