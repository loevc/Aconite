"""离线诊断对话。候选方案由运行时提供，用户只能缩小选择范围。"""

from dataclasses import dataclass

from .runtime import Policies

CASES = {"intent-many": (72,), "intent-empty": (72,)}
CASES.update({case: (72, 73) for case in ("ask-first", "ask-tie")})
FIELDS = ("service", "tool")


@dataclass(frozen=True)
class Edit:
    field: str
    values: frozenset[str] | None = None


LOGS = Edit("tool", frozenset({"logs"}))
API = Edit("service", frozenset({"api"}))
WORKER = Edit("service", frozenset({"worker"}))
EDITS = {
    "edit-target": ((LOGS,), (API, WORKER)),
    "edit-clear": ((LOGS,), (WORKER, Edit("tool"))),
    "edit-stop": ((LOGS,), (Edit("cancel"), WORKER)),
}
CASES.update({case: (72, 73, 74) for case in EDITS})


@dataclass(frozen=True)
class Option:
    service: str
    tool: str


OPTIONS = (Option("api", "status"), Option("api", "logs"), Option("api", "disk"),
           Option("worker", "status"), Option("worker", "logs"))


def candidates(policy: Policies, filters: dict[str, frozenset[str]]) -> tuple[Option, ...]:
    if policy.narrow is None:
        raise ValueError("需要 LAB-72")
    options = policy.narrow(OPTIONS, filters.copy())
    if not isinstance(options, tuple) or any(o not in OPTIONS for o in options):
        raise ValueError("选择了未提供的方案")
    if len(set(options)) != len(options):
        raise ValueError("重复方案")
    return options


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in EDITS:
        return replay(policy, EDITS[case])
    filters = {"service": frozenset({"api"})}
    if case == "intent-empty":
        filters = {"service": frozenset({"worker"}), "tool": frozenset({"disk"})}
    if case == "ask-first":
        filters = {}
    elif case == "ask-tie":
        filters = {"tool": frozenset({"status", "logs"})}
    options = candidates(policy, filters)
    trace = ("choices=" + ",".join(f"{o.service}/{o.tool}" for o in options),)
    if 73 in CASES[case]:
        trace += (prompt(policy, options),)
    return trace


def prompt(policy: Policies, options: tuple[Option, ...]) -> str:
    if policy.question is None:
        raise ValueError("需要 LAB-73")
    field = policy.question(options, FIELDS)
    if field is None:
        return "ask=none"
    if field not in FIELDS:
        raise ValueError("未知追问字段")
    values = dict.fromkeys(getattr(o, field) for o in options)
    if len(values) < 2:
        raise ValueError("追问无法区分候选")
    return f"ask={field} [{', '.join(values)}]"


def replay(policy: Policies, batches: tuple[tuple[Edit, ...], ...]) -> tuple[str, ...]:
    if policy.revise is None:
        raise ValueError("需要 LAB-74")
    filters = {}
    trace = []
    for turn, edits in enumerate(batches, 1):
        filters = policy.revise(filters.copy(), edits)
        if any(edit.field == "cancel" for edit in edits) and filters is not None:
            raise ValueError("取消后不能继续")
        if filters is None:
            trace.append(f"turn={turn} cancelled")
            break
        if not isinstance(filters, dict) or any(k not in FIELDS or not isinstance(v, frozenset)
                                                for k, v in filters.items()):
            raise ValueError("无效的偏好快照")
        options = candidates(policy, filters)
        names = ",".join(f"{o.service}/{o.tool}" for o in options)
        trace.append(f"turn={turn} choices={names} {prompt(policy, options)}")
    return tuple(trace)
