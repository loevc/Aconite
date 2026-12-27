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
    if case == "inventory-demo":
        return (f"ops={','.join(SCOPE)} now=15 deadline=55",
                f"q1={ACK_B.volume},{ACK_A.volume} only received {ACK_B.volume}={SOON}",
                f"d sampled=12 {STEADY}", f"e sampled=15 {SAFE}")
    result = inventory(policy, REPORTS[case])
    return tuple(f"{label}={','.join(names) or '-'}" for label, names in (
        ("确定", result.certain), ("可能", result.possible),
        ("缺数据", result.missing), ("已排除", result.excluded)))
