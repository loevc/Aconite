"""LAB-359 对账 Agent 向多人共享摘要时，模型最多能看到哪些字段？

owner 是目标账户。issues 为 LAB-358 已排序的内部结果。grants 是可信服务为
每个接收者返回的一份权限快照，None 表示此人没有授权。先校验 limit 是
1 到 50 的整数，排除 bool，非法抛 ValueError。若没有读者、任何人缺授权
或任一授权的 owner 不匹配，统一返回 UsageReport((), False)。

只保留目标账户的问题。request=None 的账户级问题要求所有读者的 account
均为 True。其余问题要求该请求号出现在每位读者的 requests 中。两种权限
彼此独立。保持原顺序，同一请求的不同问题分别保留。为每行构造 ReportItem，
保留 kind 和 request。仅当全体读者均有 amounts 权限时保留原 delta（含 0
与负数），否则用 None。禁止将内部 BalanceIssue 或 owner 带入返回值。

返回 UsageReport(items, more)，items 为前 limit 条可见结果组成的 tuple。
只有可见结果超过 limit 时 more 才为 True。不能暴露隐藏行数量或存在性。
输入快照在本次调用内固定。提示：类比 Java 服务层将内部实体投影为 DTO。
复盘：如果先把全量异常发给模型，再要求模型隐藏金额，哪些信息已越过权限边界？
"""

from dataclasses import replace

from .usage_ledger import BalanceIssue
from .usage_report import ReportGrant, ReportItem, UsageReport

HOOK = "disclose_usage"


def solve(owner: str, issues: tuple[BalanceIssue, ...], grants: tuple[ReportGrant | None, ...],
          limit: int) -> UsageReport:
    raise NotImplementedError("TODO LAB-359")


def check():
    lead = ReportGrant("A", True, frozenset(("r1", "r2")), True)
    peer = ReportGrant("A", False, frozenset(("r1",)), False)
    issues = (BalanceIssue("A", "spent", None, -3), BalanceIssue("A", "final_hold", "r1", 3),
              BalanceIssue("A", "final_hold", "r2", 8), BalanceIssue("B", "final_hold", "r1", 7))
    empty = UsageReport((), False)
    for grants in ((), (None,), (lead, None), (replace(lead, owner="B"), lead)):
        assert solve("A", issues, grants, 1) == empty
    assert solve("A", (), (lead,), 50) == empty
    masked = UsageReport((ReportItem("final_hold", "r1", None),), False)
    for grants in ((lead, peer), (peer, lead), (lead, peer, lead)):
        assert solve("A", issues, grants, 1) == masked
        assert solve("A", (issues[1],), grants, 1) == masked
    assert solve("A", issues, (lead,), 1) == UsageReport((ReportItem("spent", None, -3),), True)
    account = replace(peer, account=True, requests=frozenset())
    assert solve("A", issues, (lead, account), 2) == UsageReport((ReportItem("spent", None, None),), False)
    assert solve("A", issues, (lead, peer, account), 2) == empty
    orphan = (BalanceIssue("A", "orphan", "r1", 0), issues[1])
    assert solve("A", orphan, (lead,), 2) == UsageReport(
        (ReportItem("orphan", "r1", 0), ReportItem("final_hold", "r1", 3)), False)
    assert solve("A", orphan, (lead, peer), 1) == UsageReport((ReportItem("orphan", "r1", None),), True)
    for bad in (0, 51, True, 1.0):
        try:
            solve("A", (), (), bad)
        except ValueError:
            continue
        raise AssertionError("先校验展示上限")
