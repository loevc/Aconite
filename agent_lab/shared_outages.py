"""用同一批请求上的联合观测，检验备用工具是否真的能接替首选。"""

from dataclasses import dataclass
from fractions import Fraction

from .runtime import Policies
from .timed_refresh import ROUTES, Slot, windows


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


@dataclass(frozen=True)
class Option:
    names: tuple[str, ...]
    bill: int
    forecasts: tuple[Forecast, ...]


# 已排定的候选日程。只比较给定日程，不搜索所有排列。
D, M, R = Slot("direct", 116), Slot("mirror", 124), Slot("relay", 126)
MENUS = ((D,), (M,), (R,), (M, R), (D, M), (D, M, R))
TARGETS = {
    "robust-split": (("split",), 3, Fraction(9, 10)),
    "robust-both": (tuple(PROFILES), 3, Fraction(9, 10)),
    "robust-cheap": (tuple(PROFILES), 3, Fraction(4, 5)),
    "robust-perfect": (tuple(PROFILES), 6, Fraction(1)),
    "robust-tight": (tuple(PROFILES), 2, Fraction(9, 10)),
}
CASES.update({case: (181, 184, 185, 186) for case in TARGETS})


def compare(policy, profiles, budget, floor):
    if policy.robust_choice is None:
        raise ValueError("需要 LAB-186")
    bounds = windows(policy, 110, 10)
    costs = {route.name: route.cost for route in ROUTES}
    options = []
    for menu in MENUS:
        if any(not bounds[s.name] or not bounds[s.name][0] <= s.start <= bounds[s.name][1]
               for s in menu):
            continue
        names = tuple(s.name for s in menu)
        estimates = tuple(forecast(policy, key, names) for key in profiles)
        options.append(Option(names, sum(costs[k] for k in names), estimates))
    choice = policy.robust_choice(tuple(options), budget, floor)
    if choice is None:
        return ("no qualifying plan",)
    if choice not in options:
        raise ValueError("只能选择给定日程")
    return (" -> ".join(choice.names) + f" bill={choice.bill}",
            *(f"{key} success={f.success} expected_cost={f.cost}"
              for key, f in zip(profiles, choice.forecasts)))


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
    if case in TARGETS:
        return compare(policy, *TARGETS[case])
    if case in CHAINS:
        result = forecast(policy, *CHAINS[case])
        return (f"success={result.success} expected_cost={result.cost}",)
    profile, missed, name = PROBES[case]
    value = chance(policy, profile, missed, name)
    return ("impossible history" if value is None else f"{name} success={value}",)
