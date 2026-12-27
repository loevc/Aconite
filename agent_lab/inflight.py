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


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "flight-demo":
        return ("第 1 轮发出 log-1 和 status-1。", "第 2 轮用户撤销日志授权，取消通知尚未确认。",
                "第 3 轮用户再次授权，发出 log-3。此时 log-1 的响应才到达。")
    history, requests, cancelled = FLIGHTS[case]
    groups = classify(policy, requests, grants(policy, HISTORIES[history]), cancelled)
    return tuple(f"{label}={','.join(getattr(groups, label)) or '-'}" for label in ("keep", "cancel", "drain"))
