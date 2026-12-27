"""更正后按可用工具重建依据。计划中的可能产出不计入已知事实。"""

from dataclasses import dataclass

from .corrections import SNAPSHOTS
from .runtime import Policies


# 新读数用新 ID，已被撤回的 disk-2 永远不能通过补查恢复。
PATHS = (frozenset({"logs-1", "disk-4"}), frozenset({"logs-1", "probe-3", "host-match"}))
KNOWN = SNAPSHOTS["derive-unbound"]
NEEDS = {"needs-both": (KNOWN, frozenset()), "needs-only": (KNOWN, frozenset({"host-match"})),
         "needs-none": (KNOWN, frozenset({"host-match", "disk-4"})),
         "needs-met": (SNAPSHOTS["derive-backup"], frozenset())}
CASES = {case: (162,) for case in NEEDS}
CASES["needs-demo"] = ()


@dataclass(frozen=True)
class Probe:
    name: str
    cost: int
    offers: frozenset[str]


TOOLS = (Probe("bind", 1, frozenset({"host-match"})),
         Probe("disk", 3, frozenset({"disk-4"})),
         Probe("logs", 2, frozenset({"logs-1"})),
         Probe("snapshot", 3, frozenset({"disk-4", "logs-1"})))
PRICES = {"cover-bind": (KNOWN, 3), "cover-snapshot": (frozenset({"probe-3"}), 3),
          "cover-tight": (frozenset({"probe-3"}), 2)}
CASES.update({case: (162, 163) for case in PRICES})
RUNS = {"recheck-bound": (KNOWN, 4, {}),
        "recheck-switch": (KNOWN, 4, {"bind": frozenset()}),
        "recheck-short": (KNOWN, 3, {"bind": frozenset()}),
        "recheck-partial": (frozenset({"probe-3"}), 4, {"snapshot": frozenset({"logs-1"})})}
CASES.update({case: (162, 163, 164) for case in RUNS})


def run_recheck(policy, initial, budget, overrides, *, tools=TOOLS):
    if policy.recheck_loop is None:
        raise ValueError("需要 LAB-164")
    known, remaining, balance = initial, tools, budget
    trace = []
    pending = None
    finished = False

    def propose(facts, tools, available):
        nonlocal pending, finished
        if finished or (facts, tools, available) != (known, remaining, balance) or pending is not None:
            raise ValueError("重新规划前请核对证据、工具和余额")
        possible = frozenset().union(*(t.offers for t in tools))
        excluded = frozenset().union(*PATHS) - facts - possible
        groups = residual(policy, facts, excluded)
        names = choose(policy, groups, tools, available)
        pending = names[0] if names else None
        finished = not names
        return names

    def invoke(name):
        nonlocal known, remaining, balance, pending
        if pending is None or name != pending:
            raise ValueError("必须按最新计划执行一项检查")
        tool = next(t for t in remaining if t.name == name)
        remaining = tuple(t for t in remaining if t.name != name)
        balance -= tool.cost
        pending = None
        obtained = overrides.get(name, tool.offers)
        known = known | obtained
        trace.append(f"{name} received={','.join(sorted(obtained)) or '-'} balance={balance}")
        return obtained

    result = policy.recheck_loop(initial, tools, budget, propose, invoke)
    if not isinstance(result, frozenset) or result != known or not finished:
        raise ValueError("最终证据必须与实际调用记录一致")
    evidence = next((group for group in PATHS if group <= known), None)
    if evidence is None:
        return (*trace, "依据不足，仍需复核。")
    return (*trace, "空间不足可能与故障有关，依据 " + ", ".join(sorted(evidence)))


def choose(policy, groups, tools, budget):
    if policy.cover_path is None:
        raise ValueError("需要 LAB-163")
    names = policy.cover_path(groups, tools, budget)
    if names is None:
        return None
    if not isinstance(names, tuple) or any(type(n) is not str for n in names):
        raise ValueError("计划应为工具名元组")
    selected = tuple(t for t in tools if t.name in names)
    if tuple(sorted(t.name for t in selected)) != names or sum(t.cost for t in selected) > budget:
        raise ValueError("计划含重复、未知、乱序或超预算的调用")
    possible = frozenset().union(*(t.offers for t in selected))
    if not any(g <= possible for g in groups):
        raise ValueError("计划不能覆盖任何完整路径")
    return names


def residual(policy, known, excluded):
    if policy.residual_needs is None:
        raise ValueError("需要 LAB-162")
    groups = policy.residual_needs(PATHS, known, excluded)
    if not isinstance(groups, tuple) or any(not isinstance(g, frozenset) or
                                           g & (known | excluded) for g in groups):
        raise ValueError("需要尚可取得的缺项组合")
    return groups


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in RUNS:
        return run_recheck(policy, *RUNS[case])
    if case in PRICES:
        known, budget = PRICES[case]
        names = choose(policy, residual(policy, known, frozenset()), TOOLS, budget)
        return ("unaffordable" if names is None else "plan=" + ",".join(names),)
    if case == "needs-demo":
        return ("已撤回 disk-2，不能继续引用。", "保留 logs-1 告警与 probe-3 备用读数。",
                "路径一：重新读取目标主机的磁盘，可能取得 disk-4。",
                "路径二：核对备用探针的主机身份，可能取得 host-match。")
    groups = residual(policy, *NEEDS[case])
    return tuple(" + ".join(sorted(g)) or "supported" for g in groups) or ("unreachable",)
