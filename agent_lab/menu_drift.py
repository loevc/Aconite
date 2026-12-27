"""离线回放模型看到工具目录之后发生的变更。"""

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


def changes(policy, before, after):
    if policy.schema_drift is None:
        raise ValueError("需要 LAB-172")
    return policy.schema_drift(ROOTS.copy(), before.copy(), after.copy())


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "drift-demo":
        return (f"roots={ROOTS}", f"published={DEFS}", f"current={WINDOW}")
    affected = changes(policy, DEFS, VERSIONS[case])
    return ("affected=" + (",".join(affected) or "none"),)
