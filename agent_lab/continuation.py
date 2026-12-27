"""在只读补查中断后恢复。每次演练从独立的内存事件日志开始。"""

from dataclasses import dataclass

from .recheck import KNOWN, TOOLS, Probe, run_recheck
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
BOUND = Entry("r1", "bind", frozenset({"host-match"}))
MAIL = {"mail-wait": (PARTIAL,), "mail-bound": (BOUND, PARTIAL, BOUND),
        "mail-empty": (EMPTY, EMPTY), "mail-conflict": (EMPTY, BOUND)}
CASES.update({case: (165, 166) for case in MAIL})
CURRENT = (TOOLS[0], Probe("disk", 4, TOOLS[1].offers), TOOLS[2], TOOLS[3])
ALL = frozenset().union(*(t.offers for t in CURRENT))
CATALOGS = {"catalog-price": (CURRENT, ALL), "catalog-narrow": (TOOLS, frozenset({"disk-4"})),
            "catalog-closed": (CURRENT, frozenset({"disk-4"}))}
CASES.update({case: (165, 167) for case in CATALOGS})
RESUMES = {"resume-waiting": ("mail-wait", "catalog-price"),
           "resume-confirmed": ("mail-bound", "catalog-price"),
           "resume-snapshot": ("mail-empty", "catalog-price"),
           "resume-expensive": ("mail-empty", "catalog-closed"),
           "resume-disputed": ("mail-conflict", "catalog-price")}
CASES.update({case: tuple(range(162, 169)) for case in RESUMES})


def resume(policy, mail_case, catalog_case):
    if policy.resume_probes is None:
        raise ValueError("需要 LAB-168")
    cursor = restore(policy, "cursor-open")
    state = {}

    def settle(current):
        if current != cursor or "cursor" in state:
            raise ValueError("只能核对原始在途请求一次")
        state["cursor"] = reconcile(policy, current, MAIL[mail_case])
        return state["cursor"]

    def select(current):
        if current != state.get("cursor") or current.pending or "tools" in state:
            raise ValueError("只有完成对账后才能选择工具")
        state["tools"] = refresh(policy, current, *CATALOGS[catalog_case])
        return state["tools"]

    def proceed(facts, tools, balance):
        current = state.get("cursor")
        if (current is None or "tools" not in state or "report" in state or
                (facts, tools, balance) != (current.known, state["tools"], current.balance)):
            raise ValueError("只能从最新核验状态继续一次")
        state["report"] = run_recheck(policy, facts, balance, {}, tools=tools)
        return state["report"]

    output = policy.resume_probes(cursor, settle, select, proceed)
    if "cursor" not in state:
        raise ValueError("缺少在途请求核对")
    if state["cursor"].pending is not None and output is None:
        return ("waiting r1",)
    if "report" not in state or output != state["report"]:
        raise ValueError("请返回补查循环的原始报告")
    return output


def refresh(policy, cursor, catalog, allowed):
    if policy.refresh_probes is None:
        raise ValueError("需要 LAB-167")
    tools = policy.refresh_probes(cursor, catalog, allowed)
    if not isinstance(tools, tuple) or any(not isinstance(t, Probe) or t not in catalog for t in tools):
        raise ValueError("只能使用当前目录中的工具")
    if any(t.name in cursor.spent_tools or not t.offers <= allowed or t.cost > cursor.balance for t in tools):
        raise ValueError("恢复计划含已用、越权或超预算的工具")
    return tools


def reconcile(policy, cursor, mail):
    if policy.reconcile_probe is None:
        raise ValueError("需要 LAB-166")
    receipt = policy.reconcile_probe(cursor.pending, mail)
    if receipt is None:
        return cursor
    if not isinstance(receipt, Entry) or receipt not in mail or cursor.pending is None:
        raise ValueError("无法确认回执来源")
    initial, entries = LOGS["cursor-open"]
    updated = policy.replay_probes(initial, TOOLS, 4, (*entries, receipt))
    if not isinstance(updated, Cursor) or updated.pending is not None or updated.balance != cursor.balance:
        raise ValueError("回执必须结束在途请求且不重复扣费")
    return updated


def restore(policy, case):
    if policy.replay_probes is None:
        raise ValueError("需要 LAB-165")
    initial, entries = LOGS[case]
    cursor = policy.replay_probes(initial, TOOLS, 4, entries)
    if not isinstance(cursor, Cursor):
        raise ValueError("需要 Cursor 恢复状态")
    return cursor


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in RESUMES:
        return resume(policy, *RESUMES[case])
    if case in CATALOGS:
        tools = refresh(policy, restore(policy, "cursor-empty"), *CATALOGS[case])
        return tuple(f"{tool.name} cost={tool.cost}" for tool in tools) or ("none",)
    if case == "cursor-demo":
        return ("预算 4 点，bind 调用费用 1 点。", "现场 A 只记录了发起调用 r1。",
                "现场 B 还收到 r1 的回执，未取得任何新证据。")
    if case in MAIL:
        cursor = reconcile(policy, restore(policy, "cursor-open"), MAIL[case])
    else:
        cursor = restore(policy, case)
    return (f"balance={cursor.balance} pending={cursor.pending.ticket if cursor.pending else '-'}",
            "spent=" + ",".join(sorted(cursor.spent_tools)), "known=" + ",".join(sorted(cursor.known)))
