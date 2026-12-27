"""引用问答综合演练。模型、工具回执和时钟均为离线脚本。"""

from dataclasses import dataclass, replace

from .repair_bench import PRICED, compare
from .runtime import Policies


@dataclass(frozen=True)
class Limits:
    credits: int
    per_attempt: int
    remaining_ms: int
    attempt_ms: int
    render_ms: int


ROOM = Limits(6, 3, 90, 40, 10)
LIMITS = {
    "allowance-wide": ("sensitivity-wide", ROOM),
    "allowance-thin": ("sensitivity-thin", ROOM),
    "allowance-short": ("sensitivity-wide", replace(ROOM, remaining_ms=89)),
    "allowance-low": ("sensitivity-wide", replace(ROOM, credits=2)),
    "allowance-stop": ("sensitivity-wide", replace(ROOM, remaining_ms=9)),
}
CASES = {key: (246, 247, 248, 249) for key in LIMITS}
CASES["allowance-demo"] = ()


def allowance(policy, scenario):
    if policy.repair_sensitivity is None or policy.repair_allowance is None:
        raise ValueError("需要 LAB-248 和 LAB-249")
    source, limits = LIMITS[scenario]
    baseline, candidate, price = PRICED[source]
    effect = compare(policy, baseline, candidate)
    evidence = policy.repair_sensitivity(effect.tickets, price)
    count = policy.repair_allowance(evidence, limits)
    if count is not None and (
        type(count) is not int or count not in (0, 1, 2)
        or count * limits.per_attempt > limits.credits
        or count * limits.attempt_ms + limits.render_ms > limits.remaining_ms
        or (count == 2 and not evidence.robust)
    ):
        raise ValueError("修订额度超出已评测范围或现场资源")
    return count


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "allowance-demo":
        return ("剩余 90 ms，最终答复预留 10 ms，每次修订最多 40 ms。",
                "可用 6 点，每次修订 3 点。评测比较过一次和两次修订。")
    count = allowance(policy, case)
    return ("deadline" if count is None else f"max_revisions={count}",)
