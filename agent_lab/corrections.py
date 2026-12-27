"""只读工单的证据更正与追问。每次按当前可信证据重新核验报告。"""

from dataclasses import dataclass

from .excerpts import CLAIMS
from .runtime import Policies


@dataclass(frozen=True)
class Rule:
    claim: str
    needs: frozenset[str]


RULES = (
    Rule("suspect", frozenset({"disk-full", "space-alert"})),
    Rule("space-alert", frozenset({"logs-1"})),
    Rule("disk-full", frozenset({"disk-2"})),
    Rule("disk-full", frozenset({"probe-3", "host-match"})),
)
ORDER = ("disk-full", "space-alert", "suspect")
ORIGINAL = frozenset({"disk-2", "logs-1"})
SNAPSHOTS = {"derive-full": ORIGINAL, "derive-log": ORIGINAL - {"logs-1"},
             "derive-backup": frozenset({"logs-1", "probe-3", "host-match"}),
             "derive-unbound": frozenset({"logs-1", "probe-3"})}
CASES = {case: (159,) for case in SNAPSHOTS}
CASES["derive-demo"] = ()
ALL_FACTS = ORIGINAL | SNAPSHOTS["derive-backup"]
PROOFS = {"proof-disk": (ALL_FACTS, "disk-full"), "proof-suspect": (ALL_FACTS, "suspect"),
          "proof-missing": (SNAPSHOTS["derive-unbound"], "suspect")}
CASES.update({case: (159, 160) for case in PROOFS})
FOLLOWUPS = {"follow-keep": ("derive-full", ALL_FACTS),
             "follow-recite": ("derive-full", SNAPSHOTS["derive-backup"]),
             "follow-withdraw": ("derive-full", SNAPSHOTS["derive-unbound"]),
             "follow-restore": ("derive-unbound", SNAPSHOTS["derive-backup"])}
CASES.update({case: (159, 160, 161) for case in FOLLOWUPS})
TEXT = {"disk-full": "磁盘使用率为 100%", "space-alert": "日志出现空间不足告警",
        "suspect": "空间不足可能与故障有关，需要复核"}
VERBS = {"keep": "保留", "recite": "更新依据", "withdraw": "撤回", "add": "新增"}


@dataclass(frozen=True)
class Revision:
    claim: str
    action: str
    refs: frozenset[str]


def follow_up(policy, previous, facts):
    if policy.revise_claims is None:
        raise ValueError("需要 LAB-161")
    old = {"space-alert": frozenset({"logs-1"})}
    if previous == "derive-full":
        old.update({"disk-full": frozenset({"disk-2"}), "suspect": ORIGINAL})
    choices = {key: proofs(policy, facts, key) for key in ORDER}
    rows = policy.revise_claims(ORDER, old.copy(), choices.copy())
    expected = tuple(key for key in ORDER if key in old or choices[key])
    if (not isinstance(rows, tuple) or any(not isinstance(r, Revision) for r in rows)
            or tuple(r.claim for r in rows) != expected):
        raise ValueError("更正记录缺失、重复或顺序错误")
    lines = []
    for row in rows:
        if row.action not in VERBS or not isinstance(row.refs, frozenset):
            raise ValueError("无效的更正记录")
        if row.action == "withdraw":
            if row.refs or choices[row.claim]:
                raise ValueError("撤回项必须已失去依据且不再附引用")
            lines.append(f"撤回原判断「{TEXT[row.claim]}」")
        else:
            if row.refs not in choices[row.claim]:
                raise ValueError("不得继续使用失效的依据")
            lines.append(f"{VERBS[row.action]}「{TEXT[row.claim]}」 [{', '.join(sorted(row.refs))}]")
    if not choices["suspect"]:
        lines.append(CLAIMS["unknown"])
    return tuple(lines)


def proofs(policy, facts, claim):
    if policy.minimal_supports is None:
        raise ValueError("需要 LAB-160")
    if policy.derive_claims is None:
        raise ValueError("需要 LAB-159")

    def supports(subset):
        if not isinstance(subset, frozenset) or not subset <= facts:
            raise ValueError("只能核对当前快照内的原始证据")
        return claim in derive(policy, subset)

    groups = policy.minimal_supports(facts, supports)
    if not isinstance(groups, tuple) or any(not supports(group) for group in groups):
        raise ValueError("证据组合无法支持目标结论")
    return groups


def derive(policy, facts):
    if policy.derive_claims is None:
        raise ValueError("需要 LAB-159")
    claims = policy.derive_claims(facts, RULES)
    if not isinstance(claims, frozenset) or not claims.issubset(ORDER):
        raise ValueError("需要报告条目的 frozenset")
    return claims


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in FOLLOWUPS:
        return follow_up(policy, *FOLLOWUPS[case])
    if case in PROOFS:
        groups = proofs(policy, *PROOFS[case])
        return tuple(" + ".join(sorted(group)) for group in groups) or ("unsupported",)
    if case == "derive-demo":
        return ("首次报告", *(CLAIMS[key] for key in ORDER),
                "追问前更正：disk-2 读数属于另一台主机，现已撤回。",
                "补充证据：probe-3 也读到 100%，尚未确认主机。")
    supported = derive(policy, SNAPSHOTS[case])
    return tuple(key for key in ORDER if key in supported)
