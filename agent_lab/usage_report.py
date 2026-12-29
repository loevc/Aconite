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


@dataclass(frozen=True)
class ReportSnapshot:
    revision: int
    report: UsageReport


def delivery_scene(policy, case):
    if case == "trace-share-check-demo":
        return ("第 7 版只有负责人，草稿含冻结点数。生成期间加入了不能看金额的协作者。",
                "发送前先查权限再发送，两个动作之间还可能发生什么？")
    if policy.deliver_report is None:
        raise ValueError("需要 LAB-360")
    flow = case == "trace-share-check-flow"
    if flow and (policy.audit_usage is None or policy.disclose_usage is None):
        raise ValueError("需要 LAB-358、359")
    lead = ReportGrant(OWNER, True, frozenset(("gen-7",)), True)
    peer = replace(lead, amounts=False)
    private = UsageReport((ReportItem("final_hold", "gen-7", 10),), False)
    shared = UsageReport((ReportItem("final_hold", "gen-7", None),), False)
    revoked = case == "trace-share-check-revoke"
    busy = case == "trace-share-check-busy"
    version = 7
    events, delivered = [], []
    with inbox() as path:
        if flow:
            prepare_ledger(path)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE stream_usage SET final=1 WHERE request='gen-7'")

        def load():
            events.append(("load", version))
            if version > 7 and revoked:
                return None
            report = private if version == 7 else shared
            if flow:
                source = inspect_ledger(path, policy.audit_usage)
                if source != (BalanceIssue("乙", "final_hold", "gen-7", 40),
                              BalanceIssue(OWNER, "final_hold", "gen-7", 10)):
                    raise ValueError("核对原始请求的冻结额")
                grants = (lead,) if version == 7 else (lead, peer)
                actual = policy.disclose_usage(OWNER, source, grants, 1)
                if actual != report:
                    raise ValueError("必须在模拟生成前按本版读者权限筛选")
                report = actual
            return ReportSnapshot(version, report)

        def render(report):
            nonlocal version
            if report != (private if version == 7 else shared):
                raise ValueError("不能按旧授权生成草稿")
            events.append(("render", version))
            if version == 7 or busy:
                version += 1
            return "gen-7 冻结 10 点" if report == private else "gen-7 终态仍有冻结额"

        def deliver_if_current(revision, text):
            events.append(("send", revision))
            if revision != version:
                return False
            delivered.append(text)
            return True

        result = policy.deliver_report(load, render, deliver_if_current, 2)
    expected = [("load", 7), ("render", 7), ("send", 7), ("load", 8)]
    if not revoked:
        expected.extend([("render", 8), ("send", 8)])
    status = "revoked" if revoked else "busy" if busy else "sent"
    if events != expected or result != status or delivered != (["gen-7 终态仍有冻结额"] if status == "sent" else []):
        raise ValueError("检查草稿绑定的版本、重试上限和实际交付内容")
    return ({"sent": "旧稿被拒绝，重新生成后仅交付不含点数的共享摘要。",
             "revoked": "复核时授权已撤回，没有交付草稿。",
             "busy": "连续两次版本变化，停止生成，未交付。"}[status],)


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
