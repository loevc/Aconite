"""第 200 题综合演练。模型草稿和工具读数均为离线样本。"""

from dataclasses import dataclass, replace

from .runtime import Policies


@dataclass(frozen=True)
class Evidence:
    ticket: str
    turn: int
    call: str
    tool: str
    percent: int


TICKET = "DB-7"
TURN = 3
QUESTION = "DB-7 的磁盘用量是多少？请注明读数来源。"
READING = Evidence(TICKET, TURN, "req-2", "direct", 42)
PRIOR = replace(READING, turn=2, percent=100)
DRAFT = {"call": "req-2", "tool": "direct", "percent": 42}
DRAFTS = {
    "disk-grounded": ((PRIOR, READING), DRAFT),
    "disk-stale": ((PRIOR, READING), dict(DRAFT, percent=100)),
    "disk-mixed": ((READING,), dict(DRAFT, tool="mirror")),
    "disk-ambiguous": ((READING, replace(READING, percent=41)), DRAFT),
}
CASES = {case: (199,) for case in DRAFTS}
CASES["disk-draft-demo"] = ()


def verify(policy, evidence, draft):
    if policy.verify_disk is None:
        raise ValueError("需要 LAB-199")
    selected = policy.verify_disk(TICKET, TURN, evidence, draft.copy())
    if selected is not None and selected not in evidence:
        raise ValueError("引用必须来自实际读数")
    return selected


def render(selected):
    if selected is None:
        return "草稿未通过核验，本轮无法确认磁盘用量。"
    return (f"{selected.ticket} 本轮观测到的磁盘用量为 {selected.percent}%。"
            f"来源 {selected.tool}，调用 {selected.call}。")


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "disk-draft-demo":
        return (QUESTION, f"turn={TURN}", str(PRIOR), str(READING), f"draft={DRAFTS['disk-stale'][1]}")
    return (render(verify(policy, *DRAFTS[case])),)
