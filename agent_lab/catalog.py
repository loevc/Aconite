"""离线工具目录，描述开销和评分均为教学数据。"""

from dataclasses import dataclass

from .runtime import Policies, SAMPLES


@dataclass(frozen=True)
class Card:
    name: str
    domain: str
    cost: int
    score: int


REGISTRY = (
    Card("status", "db", 3, 5),
    Card("restart", "db", 1, 99),
    Card("logs", "db", 3, 6),
    Card("disk", "host", 5, 9),
)
READ_ONLY = frozenset({"status", "logs", "disk"})


@dataclass(frozen=True)
class Case:
    budget: int
    domains: tuple[str, ...] = ("db", "host")


CASES = {"catalog": Case(6), "narrow": Case(5), "db-only": Case(12, ("db",))}


def lessons(case: Case) -> set[int]:
    return {25}


def discover(policy: Policies, domains: tuple[str, ...], budget: int) -> tuple[Card, ...]:
    if policy.pack is None:
        raise ValueError("目录选择需要先完成 LAB-25")
    pool = tuple(card for card in REGISTRY if card.domain in domains
                 and card.name in READ_ONLY and card.name in SAMPLES)
    names = policy.pack(pool, budget)
    if type(names) is not tuple or any(type(name) is not str for name in names):
        raise ValueError("工具名必须组成元组")
    selected = tuple(card for card in pool if card.name in names)
    if tuple(card.name for card in selected) != names or sum(c.cost for c in selected) > budget:
        raise ValueError("工具越界、顺序错误或描述超额")
    return selected


def play(policy: Policies, case: Case) -> tuple[str, ...]:
    cards = discover(policy, case.domains, case.budget)
    return (f"可见工具 {tuple(c.name for c in cards)}",
            f"描述开销 {sum(c.cost for c in cards)}/{case.budget}，总分 {sum(c.score for c in cards)}")
