"""离线诊断对话。候选方案由运行时提供，用户只能缩小选择范围。"""

from dataclasses import dataclass

from .runtime import Policies

CASES = {"intent-many": (72,), "intent-empty": (72,)}
FIELDS = ("service", "tool")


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
    filters = {"service": frozenset({"api"})}
    if case == "intent-empty":
        filters = {"service": frozenset({"worker"}), "tool": frozenset({"disk"})}
    options = candidates(policy, filters)
    return ("choices=" + ",".join(f"{o.service}/{o.tool}" for o in options),)
