"""多工具调用与模型对话，使用自定义教学协议。"""

from dataclasses import dataclass

from .runtime import Policies


@dataclass(frozen=True)
class Call:
    key: str
    tool: str


@dataclass(frozen=True)
class Result:
    key: str
    tool: str
    text: str


CALLS = (Call("c2", "logs"), Call("c1", "disk"))
RESULTS = (Result("c1", "disk", "100%"), Result("c2", "logs", "no space"))
CASES = {"reorder": (39,), "orphan": (39,), "swapped": (39,)}


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.correlate is None:
        raise ValueError("调用关联需要 LAB-39")
    results = RESULTS
    if case == "orphan":
        results += (Result("c0", "status", "stopped"),)
    elif case == "swapped":
        results = (Result("c1", "logs", "no space"), Result("c2", "disk", "100%"))
    try:
        ordered = policy.correlate(CALLS, results)
    except ValueError:
        return ("整批观察被拒绝",)
    return tuple(f"{item.key} {item.tool} {item.text}" for item in ordered)
