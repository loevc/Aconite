"""使用虚构日志练习字段最小化。固定样本不连接模型或外部服务。"""

from .logtool import LOGS
from .runtime import Policies


PUBLIC = frozenset({"service", "minute", "code"})
MODEL = frozenset({"service", "code", "note", "account"})
CASES = {"view-model": (109,), "view-operator": (109,), "view-none": (109,)}


def record(row, account):
    return {"service": row.service, "minute": row.minute, "code": row.code,
            "account": account, "note": "synthetic-private-note", "internal": "private-debug"}


def view(policy, raw, requested):
    if policy.expose is None:
        raise ValueError("需要 LAB-109")
    keys = policy.expose(tuple(raw), PUBLIC, requested)
    if (not isinstance(keys, tuple) or any(type(k) is not str or k not in raw
                                           or k not in PUBLIC or k not in requested for k in keys)
            or len(set(keys)) != len(keys)):
        raise ValueError("无效或未授权的字段选择")
    return {key: raw[key] for key in keys}


def play(policy: Policies, case: str) -> tuple[str, ...]:
    raw = record(LOGS[2], "fixture-A")
    requested = {"view-model": MODEL, "view-operator": PUBLIC,
                 "view-none": frozenset({"internal", "account"})}[case]
    return (f"visible={view(policy, raw, requested)}",)
