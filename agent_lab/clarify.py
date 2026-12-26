"""离线诊断对话。候选方案由运行时提供，用户只能缩小选择范围。"""

from dataclasses import dataclass

from .runtime import Policies, run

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
BUDGETS = {"clarify-run": 2, "clarify-limit": 1, "clarify-cancel": 2, "clarify-conflict": 2}
CASES.update({case: (72, 73, 74, 75) for case in BUDGETS})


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
    if case in BUDGETS:
        return interact(policy, case)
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


def next_field(policy: Policies, options: tuple[Option, ...]) -> str | None:
    if policy.question is None:
        raise ValueError("需要 LAB-73")
    field = policy.question(options, FIELDS)
    if field is None:
        return None
    if field not in FIELDS:
        raise ValueError("未知追问字段")
    values = dict.fromkeys(getattr(o, field) for o in options)
    if len(values) < 2:
        raise ValueError("追问无法区分候选")
    return field


def prompt(policy: Policies, options: tuple[Option, ...]) -> str:
    field = next_field(policy, options)
    if field is None:
        return "ask=none"
    values = dict.fromkeys(getattr(o, field) for o in options)
    return f"ask={field} [{', '.join(values)}]"


def apply_edits(policy, current, edits):
    updated = policy.revise(current.copy(), edits)
    if updated is None:
        return None
    if any(edit.field == "cancel" for edit in edits):
        raise ValueError("取消后不能继续")
    if not isinstance(updated, dict) or any(k not in FIELDS or not isinstance(v, frozenset)
                                           for k, v in updated.items()):
        raise ValueError("无效的偏好快照")
    return updated


def replay(policy: Policies, batches: tuple[tuple[Edit, ...], ...]) -> tuple[str, ...]:
    if policy.revise is None:
        raise ValueError("需要 LAB-74")
    filters = {}
    trace = []
    for turn, edits in enumerate(batches, 1):
        filters = apply_edits(policy, filters, edits)
        if filters is None:
            trace.append(f"turn={turn} cancelled")
            break
        options = candidates(policy, filters)
        names = ",".join(f"{o.service}/{o.tool}" for o in options)
        trace.append(f"turn={turn} choices={names} {prompt(policy, options)}")
    return tuple(trace)


def interact(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.clarify is None or policy.revise is None:
        raise ValueError("需要 LAB-74 和 LAB-75")
    remaining = BUDGETS[case]
    trace = []
    filters = {}
    while True:
        options = candidates(policy, filters)
        field = next_field(policy, options)
        action = policy.clarify(len(options), field, remaining)
        trace.append(f"left={remaining} choices={len(options)} action={action}")
        if action in ("conflict", "stop"):
            return tuple(trace)
        if action == "execute":
            if len(options) != 1:
                raise ValueError("执行需要唯一目标")
            target = options[0]
            if any(getattr(target, k) not in v for k, v in filters.items()):
                raise ValueError("目标与用户选择不符")
            result = run(Policies(), select=lambda _: target.tool, limit=1)
            trace.append(f"live={target.service}/{target.tool} {result.events[0].value}")
            return tuple(trace)
        if action != "ask" or not remaining or field is None:
            raise ValueError("无法继续追问")
        remaining -= 1
        edits = (LOGS,) if field == "tool" else (WORKER,)
        if case == "clarify-cancel" and remaining == 0:
            edits = (Edit("cancel"),)
        elif case == "clarify-conflict":
            edits = (WORKER, Edit("tool", frozenset({"disk"})))
        trace.append(f"ask={field}")
        filters = apply_edits(policy, filters, edits)
        if filters is None:
            return tuple(trace + ["cancelled"])
