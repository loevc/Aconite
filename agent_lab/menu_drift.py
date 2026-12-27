"""离线回放模型看到工具目录之后发生的变更。"""

from .dialogue import Call
from .runtime import Policies
from .tool_menu import DEFS, ROOTS, Definition


WINDOW = dict(DEFS, window=Definition("日志时间窗（秒）", ("scope",)))
VERSIONS = {
    "drift-window": WINDOW,
    "drift-host": dict(DEFS, host=Definition("目标主机 UUID")),
    "drift-unused": dict(DEFS, extra=Definition("备注")),
    "drift-missing": {k: v for k, v in DEFS.items() if k != "volume"},
}
CASES = {case: (172,) for case in VERSIONS}
CASES["drift-demo"] = ()
ALL = frozenset(ROOTS)
MIXED = (Call("a", "logs"), Call("b", "status"))
BATCHES = {
    "screen-stable": ((Call("a", "disk"), Call("b", "status")), ALL, ALL),
    "screen-drift": (MIXED, ALL, ALL),
    "screen-revoked": (MIXED, ALL, ALL - {"status"}),
    "screen-removed": ((Call("a", "disk"),), ALL - {"disk"}, ALL),
}
CASES.update({case: (172, 173) for case in BATCHES})


def changes(policy, before, after):
    if policy.schema_drift is None:
        raise ValueError("需要 LAB-172")
    return policy.schema_drift(ROOTS.copy(), before.copy(), after.copy())


def screen(policy, calls, before, after, current=ALL, grants=ALL):
    affected = changes(policy, before, after)
    if policy.screen_calls is None:
        raise ValueError("需要 LAB-173")
    verdict = policy.screen_calls(calls, ALL, current, grants, frozenset(affected))
    if verdict not in ("execute", "refresh", "reject"):
        raise ValueError("未知批次判定")
    return verdict


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in BATCHES:
        calls, current, grants = BATCHES[case]
        return (screen(policy, calls, DEFS, WINDOW, current, grants),)
    if case == "drift-demo":
        return (f"roots={ROOTS}", f"published={DEFS}", f"current={WINDOW}")
    affected = changes(policy, DEFS, VERSIONS[case])
    return ("affected=" + (",".join(affected) or "none"),)
