"""对账工具与模型之间的共享报告边界。模拟可信权限服务返回的读者快照。"""

import sqlite3
from contextlib import closing
from dataclasses import dataclass, replace

from .page_inbox import inbox
from .usage_ledger import OWNER, BalanceIssue, inspect_ledger, prepare_ledger


@dataclass(frozen=True)
class ReportGrant:
    owner: str
    account: bool
    requests: frozenset[str]
    amounts: bool


@dataclass(frozen=True)
class ReportItem:
    kind: str
    request: str | None
    delta: int | None


@dataclass(frozen=True)
class UsageReport:
    items: tuple[ReportItem, ...]
    more: bool


def disclose_scene(policy, case):
    if case == "trace-disclose-demo":
        return ("负责人能看账户差额和两条请求。协作者只能看 gen-7 的异常类型，不能看点数。",
                "共享报告只放一行。未展示的异常全都属于隐藏范围时，能提示还有更多吗？")
    if policy.disclose_usage is None:
        raise ValueError("需要 LAB-359")
    lead = ReportGrant(OWNER, True, frozenset(("gen-7", "gen-8")), True)
    peer = ReportGrant(OWNER, False, frozenset(("gen-7",)), False)
    common = BalanceIssue(OWNER, "final_hold", "gen-7", 10)
    visible = UsageReport((ReportItem("final_hold", "gen-7", None),), False)
    issues = (BalanceIssue("乙", "final_hold", "gen-7", 40),
              BalanceIssue(OWNER, "held", None, 5), common,
              BalanceIssue(OWNER, "final_hold", "gen-8", 10))

    def check(source, grants, expected):
        if policy.disclose_usage(OWNER, source, grants, 1) != expected:
            raise ValueError("先按全体读者权限筛选，再脱敏和截取，检查更多标记")

    if case == "trace-disclose-flow":
        if policy.audit_usage is None:
            raise ValueError("需要 LAB-358")
        with inbox() as path:
            prepare_ledger(path)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE wallets SET held=25 WHERE owner=?", (OWNER,))
                db.execute("UPDATE stream_usage SET final=1")
            actual = inspect_ledger(path, policy.audit_usage)
            if actual != issues:
                raise ValueError("先核对 LAB-358 的跨账户异常明细")
        check(actual, (lead, peer), visible)
        return ("共享报告只展示 gen-7 的终态冻结异常，不展示点数。",)
    if case == "trace-disclose-hidden":
        check((common,), (lead, peer), visible)
        check(issues, (lead, peer), visible)
        check(issues, (lead, replace(peer, owner="乙")), UsageReport((), False))
        return ("加入隐藏异常后，共享报告内容和更多标记均未变化。",)
    check(issues, (lead,), UsageReport((ReportItem("held", None, 5),), True))
    check(issues, (peer, lead), visible)
    return ("负责人独看时可见账户差额。协作者加入后，仅展示共同可读请求的异常类型。",)
