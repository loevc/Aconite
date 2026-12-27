"""更正后按可用工具重建依据。计划中的可能产出不计入已知事实。"""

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


def residual(policy, known, excluded):
    if policy.residual_needs is None:
        raise ValueError("需要 LAB-162")
    groups = policy.residual_needs(PATHS, known, excluded)
    if not isinstance(groups, tuple) or any(not isinstance(g, frozenset) or
                                           g & (known | excluded) for g in groups):
        raise ValueError("需要尚可取得的缺项组合")
    return groups


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "needs-demo":
        return ("已撤回 disk-2，不能继续引用。", "保留 logs-1 告警与 probe-3 备用读数。",
                "路径一：重新读取目标主机的磁盘，可能取得 disk-4。",
                "路径二：核对备用探针的主机身份，可能取得 host-match。")
    groups = residual(policy, *NEEDS[case])
    return tuple(" + ".join(sorted(g)) or "supported" for g in groups) or ("unreachable",)
