"""在授权卷清单上回答未来 40 分钟内写满的风险问题。"""

from dataclasses import dataclass

from .disk_alarm import SAFE, SOON, STEADY, classify
from .fleet import ACK_A, ACK_B, B, FRESH, PACKETS, ROUTES, match
from .runtime import Policies


@dataclass(frozen=True)
class Inventory:
    certain: tuple[str, ...]
    possible: tuple[str, ...]
    missing: tuple[str, ...]
    excluded: tuple[str, ...]


SCOPE = tuple(name for name, endpoint in ROUTES.items() if endpoint.tenant == "ops")
REPORTS = {
    "inventory-mixed": PACKETS["sample-reverse"],
    "inventory-gap": PACKETS["sample-partial"],
    "inventory-clash": PACKETS["sample-clash"],
    "inventory-empty": (),
}
CASES = {case: (207, 214, 216) for case in REPORTS}
CASES["inventory-demo"] = ()


@dataclass(frozen=True)
class Claim:
    relation: str
    count: int


@dataclass(frozen=True)
class Verdict:
    low: int
    high: int
    answer: str


QUESTIONS = {
    "count-any": Claim("at_least", 1),
    "count-all": Claim("at_least", 4),
    "count-one": Claim("exactly", 1),
    "count-limit": Claim("at_most", 3),
    "count-none": Claim("exactly", 0),
}
CASES.update({case: (207, 214, 216, 217) for case in QUESTIONS})
WORDS = {"at_least": "至少", "at_most": "至多", "exactly": "恰好"}
ANSWERS = {"yes": "是", "no": "否", "unknown": "无法确定"}


@dataclass(frozen=True)
class Draft:
    answer: str
    citations: tuple[str, ...]


DRAFTS = {
    "proof-any": ("count-any", Draft("yes", ("b",))),
    "proof-wrong": ("count-any", Draft("yes", ("a",))),
    "proof-extra": ("count-any", Draft("yes", ("b", "e"))),
    "proof-all": ("count-all", Draft("no", ("e",))),
    "proof-foreign": ("count-limit", Draft("yes", ("c",))),
    "proof-unsure": ("count-one", Draft("unknown", ())),
    "proof-overclaim": ("count-one", Draft("yes", ("b",))),
}
CASES.update({case: (207, 214, 216, 217, 218) for case in DRAFTS})
CASES["proof-demo"] = ()


def audit(policy, question, draft):
    if policy.audit_proof is None:
        raise ValueError("需要 LAB-218")
    data = inventory(policy, REPORTS["inventory-gap"])
    claim = QUESTIONS[question]
    scope = frozenset(SCOPE)

    def assess(visible):
        if not isinstance(visible, frozenset) or not visible <= scope:
            raise ValueError("可见引用超出授权范围")
        def keep(group):
            return tuple(k for k in group if k in visible)

        missing = tuple(sorted((scope - visible).union(data.missing)))
        masked = Inventory(keep(data.certain), keep(data.possible), missing, keep(data.excluded))
        return judge(policy, masked, claim).answer

    if policy.audit_proof(scope, draft, assess) is not True:
        return ("退回草稿。",)
    if not set(draft.citations) <= scope:
        raise ValueError("不能输出范围外引用")
    note = f"依据卷 {','.join(draft.citations)} 的预测。" if draft.citations else ""
    return (f"若容量和增速不变，40 分钟内{WORDS[claim.relation]} {claim.count} 个卷写满吗？",
            f"{ANSWERS[draft.answer]}。{note}")


def judge(policy, data, claim):
    if policy.count_claim is None:
        raise ValueError("需要 LAB-217")
    result = policy.count_claim(data, claim)
    if result.answer not in ANSWERS or not 0 <= result.low <= result.high <= len(SCOPE):
        raise ValueError("无效的数量判断")
    return result


def inventory(policy, packets):
    spans = match(policy, "q1", (B, FRESH), packets)
    levels = {v: classify(policy, span, 15, 15) for v, span in spans.items()}
    levels["d"] = classify(policy, STEADY, 12, 15)
    levels["e"] = classify(policy, SAFE, 15, 15)
    if policy.risk_inventory is None:
        raise ValueError("需要 LAB-216")
    result = policy.risk_inventory(SCOPE, levels)
    names = result.certain + result.possible + result.missing + result.excluded
    if sorted(names) != sorted(SCOPE):
        raise ValueError("每个授权卷必须且只能出现一次")
    return result


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "proof-demo":
        return ("至少一个卷会写满吗？", "b 确定，d 可能，a 缺数据，e 已排除。",
                *(str(DRAFTS[k][1]) for k in ("proof-any", "proof-wrong", "proof-extra")))
    if case in DRAFTS:
        return audit(policy, *DRAFTS[case])
    if case in QUESTIONS:
        claim = QUESTIONS[case]
        data = inventory(policy, REPORTS["inventory-gap"])
        verdict = judge(policy, data, claim)
        return (f"若容量和增速不变，40 分钟内{WORDS[claim.relation]} {claim.count} 个卷写满吗？",
                f"{ANSWERS[verdict.answer]}。可行数量为 {verdict.low}–{verdict.high} 个。")
    if case == "inventory-demo":
        return (f"ops={','.join(SCOPE)} now=15 deadline=55",
                f"q1={ACK_B.volume},{ACK_A.volume} only received {ACK_B.volume}={SOON}",
                f"d sampled=12 {STEADY}", f"e sampled=15 {SAFE}")
    result = inventory(policy, REPORTS[case])
    return tuple(f"{label}={','.join(names) or '-'}" for label, names in (
        ("确定", result.certain), ("可能", result.possible),
        ("缺数据", result.missing), ("已排除", result.excluded)))
