"""在只读补查中断后恢复。每次演练从独立的内存事件日志开始。"""

from dataclasses import dataclass

from .recheck import KNOWN, TOOLS
from .runtime import Policies


@dataclass(frozen=True)
class Entry:
    ticket: str
    tool: str
    received: frozenset[str] | None


@dataclass(frozen=True)
class Cursor:
    known: frozenset[str]
    spent_tools: frozenset[str]
    balance: int
    pending: Entry | None


BIND = Entry("r1", "bind", None)
EMPTY = Entry("r1", "bind", frozenset())
SNAP = Entry("r2", "snapshot", None)
PARTIAL = Entry("r2", "snapshot", frozenset({"logs-1"}))
LOGS = {"cursor-open": (KNOWN, (BIND,)), "cursor-empty": (KNOWN, (BIND, EMPTY)),
        "cursor-partial": (frozenset({"probe-3"}), (SNAP, PARTIAL)),
        "cursor-bad": (KNOWN, (BIND, PARTIAL))}
CASES = {case: (165,) for case in LOGS}
CASES["cursor-demo"] = ()


def restore(policy, case):
    if policy.replay_probes is None:
        raise ValueError("需要 LAB-165")
    initial, entries = LOGS[case]
    cursor = policy.replay_probes(initial, TOOLS, 4, entries)
    if not isinstance(cursor, Cursor):
        raise ValueError("需要 Cursor 恢复状态")
    return cursor


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "cursor-demo":
        return ("预算 4 点，bind 调用费用 1 点。", "现场 A 只记录了发起调用 r1。",
                "现场 B 还收到 r1 的回执，未取得任何新证据。")
    cursor = restore(policy, case)
    return (f"balance={cursor.balance} pending={cursor.pending.ticket if cursor.pending else '-'}",
            "spent=" + ",".join(sorted(cursor.spent_tools)), "known=" + ",".join(sorted(cursor.known)))
