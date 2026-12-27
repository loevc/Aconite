"""用户改口后的诊断证据。每轮给出用户明确允许的完整只读范围。"""

from .clarify import OPTIONS, Option
from .runtime import Policies


STATUS = Option("api", "status")
LOG = Option("api", "logs")
WORKER = Option("worker", "logs")
FULL = frozenset((STATUS, LOG))
LIMITED = frozenset((STATUS,))
Turns = tuple[frozenset[Option], ...]
HISTORIES = {
    "grant-stable": (FULL, FULL, FULL),
    "grant-narrow": (FULL, LIMITED),
    "grant-back": (FULL, LIMITED, FULL),
    "grant-switch": (FULL, frozenset((WORKER,))),
    "grant-stop": (FULL, frozenset()),
}
CASES = {name: (231,) for name in HISTORIES}
CASES["grant-demo"] = ()


def grants(policy, turns):
    if policy.grant_epochs is None:
        raise ValueError("需要 LAB-231")
    result = policy.grant_epochs(OPTIONS, turns)
    if not isinstance(result, dict) or any(key not in OPTIONS or key not in turns[-1] for key in result):
        raise ValueError("超出本轮诊断范围")
    return result


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "grant-demo":
        return ("第 1 轮：查 API 状态和日志。", "第 2 轮：只看 API 状态。", "第 3 轮：可以再查 API 日志，状态也保留。")
    active = grants(policy, HISTORIES[case])
    return tuple(f"{o.service}/{o.tool} since={active[o]}" for o in OPTIONS if o in active) or ("empty",)
