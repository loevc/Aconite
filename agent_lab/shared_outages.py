"""用同一批请求上的联合观测，检验备用工具是否真的能接替首选。"""

from dataclasses import dataclass
from fractions import Fraction

from .runtime import Policies
from .timed_refresh import ROUTES


@dataclass(frozen=True)
class World:
    weight: int
    online: frozenset[str]


ALL = frozenset(r.name for r in ROUTES)
PAIR = frozenset({"direct", "relay"})
SOLO = World(1, frozenset({"direct"}))
PROFILES = {
    "split": (World(4, ALL), World(4, PAIR), SOLO, World(1, frozenset({"mirror"}))),
    "shared": (World(5, ALL), World(3, PAIR), SOLO, World(1, frozenset())),
}
PROBES = {
    "outage-split": ("split", ("direct",), "mirror"),
    "outage-shared": ("shared", ("direct",), "mirror"),
    "outage-reverse": ("shared", ("mirror",), "relay"),
    "outage-impossible": ("split", ("direct", "mirror"), "relay"),
}
CASES = {case: (184,) for case in PROBES}
CASES["outage-demo"] = ()
CHAINS = {
    "chain-split": ("split", ("direct", "mirror", "relay")),
    "chain-shared": ("shared", ("direct", "mirror", "relay")),
    "chain-cheap": ("shared", ("mirror", "relay")),
    "chain-reverse": ("shared", ("relay", "mirror")),
}
CASES.update({case: (184, 185) for case in CHAINS})


@dataclass(frozen=True)
class Forecast:
    success: Fraction
    cost: Fraction


def forecast(policy, profile, names):
    if policy.chain_forecast is None:
        raise ValueError("需要 LAB-185")

    def lookup(missed, name):
        return chance(policy, profile, missed, name)

    costs = {route.name: route.cost for route in ROUTES}
    return policy.chain_forecast(names, costs, lookup)


def chance(policy, profile, missed, name):
    if policy.after_timeout is None:
        raise ValueError("需要 LAB-184")
    value = policy.after_timeout(PROFILES[profile], frozenset(missed), name)
    if value is not None and (not isinstance(value, Fraction) or not 0 <= value <= 1):
        raise ValueError("条件概率应为 0 到 1 的 Fraction")
    return value


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "outage-demo":
        return tuple(f"{key} x{w.weight} online={','.join(sorted(w.online)) or 'none'}"
                     for key, worlds in PROFILES.items() for w in worlds)
    if case in CHAINS:
        result = forecast(policy, *CHAINS[case])
        return (f"success={result.success} expected_cost={result.cost}",)
    profile, missed, name = PROBES[case]
    value = chance(policy, profile, missed, name)
    return ("impossible history" if value is None else f"{name} success={value}",)
