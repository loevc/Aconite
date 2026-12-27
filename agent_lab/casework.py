"""综合工单。每条规则只能支持其明确写出的结论。"""

from dataclasses import dataclass

from .runtime import Event, Policies, run


@dataclass(frozen=True)
class Rule:
    conclusion: str
    requires: tuple[Event, ...]


@dataclass(frozen=True)
class Finding:
    status: str
    missing: tuple[str, ...]
    citations: tuple[int, ...]


STOPPED = Event("status", "stopped")
SPACE = Event("logs", "no space")
FULL = Event("disk", "100%")
RULES = (
    Rule("疑似磁盘已满导致停服", (STOPPED, SPACE, FULL)),
    Rule("停服且磁盘已满，原因待查", (STOPPED, FULL)),
    Rule("停服并出现空间告警，原因待查", (STOPPED, SPACE)),
)
SAMPLES = {
    "rule-partial": (STOPPED, SPACE),
    "rule-corrected": (STOPPED, SPACE, FULL, Event("disk", "60%")),
    "rule-supported": (FULL, STOPPED, SPACE),
}
CASES = {case: (98,) for case in SAMPLES}


def assess(policy, rule, events):
    if policy.evaluate is None:
        raise ValueError("需要 LAB-98")
    finding = policy.evaluate(rule, events)
    if not isinstance(finding, Finding) or finding.status not in ("blocked", "pending", "supported"):
        raise ValueError("无效的规则判定")
    if any(type(i) is not int or not 1 <= i <= len(events) for i in finding.citations):
        raise ValueError("引用位置越界")
    if finding.status == "supported":
        if finding.missing or tuple(events[i - 1] for i in finding.citations) != rule.requires:
            raise ValueError("证据与结论不符")
        if any(any(e.tool == events[i - 1].tool for e in events[i:]) for i in finding.citations):
            raise ValueError("引用已被后续观察替代")
    return finding


def play(policy: Policies, case: str) -> tuple[str, ...]:
    finding = assess(policy, RULES[0], SAMPLES[case])
    return (f"status={finding.status}", f"missing={finding.missing}", f"citations={finding.citations}")
