"""同一现场的多种解释。预测表只代表本练习的假设空间。"""

from dataclasses import dataclass

from .runtime import Event, Policies, run


@dataclass(frozen=True)
class Cause:
    name: str
    predictions: tuple[Event, ...]


def cause(name, status, logs, disk):
    return Cause(name, (Event("status", status), Event("logs", logs), Event("disk", disk)))


CAUSES = (
    cause("storage", "stopped", "no space", "100%"),
    cause("quota", "stopped", "no space", "60%"),
    cause("deploy", "stopped", "invalid", "100%"),
    cause("stale", "running", "invalid", "60%"),
)
CASES = {"cause-pair": (86,), "cause-full": (86,), "cause-open": (86,)}


def remaining(policy, catalog, events):
    if policy.possible is None:
        raise ValueError("需要 LAB-86")
    names = policy.possible(catalog, events)
    by_name = {item.name: item for item in catalog}
    if not isinstance(names, tuple) or any(type(n) is not str or n not in by_name for n in names):
        raise ValueError("未知候选原因")
    if len(set(names)) != len(names):
        raise ValueError("重复原因")
    return tuple(by_name[name] for name in names)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    catalog = CAUSES[1:] if case == "cause-open" else CAUSES
    state = run(Policies(), limit=2 if case == "cause-pair" else 3)
    options = remaining(policy, catalog, tuple(state.events))
    trace = tuple(f"{e.tool}={e.value}" for e in state.events)
    return trace + ("possible=" + ",".join(o.name for o in options),)
