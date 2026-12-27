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
