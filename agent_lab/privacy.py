"""使用虚构日志练习字段最小化。固定样本不连接模型或外部服务。"""

from dataclasses import dataclass

from .logtool import LOGS
from .runtime import Policies


PUBLIC = frozenset({"service", "minute", "code"})
MODEL = frozenset({"service", "code", "note", "account"})
CASES = {"view-model": (109,), "view-operator": (109,), "view-none": (109,)}
TICKETS = {
    "alias-first": ("fixture-A", "fixture-B", "fixture-A"),
    "alias-next": ("fixture-B", "fixture-A", None),
}
CASES.update({name: (109, 110) for name in TICKETS})


@dataclass(frozen=True)
class Claim:
    actor: str
    codes: tuple[str, ...]
    positions: tuple[int, ...]


CLAIMS = {
    "claim-local": Claim("U1", ("FULL", "ALERT"), (1, 3)),
    "claim-mixed": Claim("U1", ("FULL", "STOP"), (1, 2)),
    "claim-repeat": Claim("U1", ("FULL", "FULL"), (1, 1)),
}
CASES.update({name: (109, 110, 111) for name in CLAIMS})
SUFFIXES = {
    "output-clean": ("，", "仅供排障"),
    "output-split": ("，fixture", "-", "A"),
    "output-two": ("，private-", "debug，synthetic-", "private-note"),
}
CASES.update({name: (109, 110, 111, 112) for name in SUFFIXES})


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


def model_rows(policy, accounts):
    if policy.aliases is None:
        raise ValueError("需要 LAB-110")
    rows = tuple(record(log, account) for log, account in zip((LOGS[2], LOGS[4], LOGS[6]), accounts, strict=True))
    labels = policy.aliases(accounts)
    if not isinstance(labels, tuple) or len(labels) != len(rows):
        raise ValueError("别名数量不符")
    output = []
    for i, (row, label) in enumerate(zip(rows, labels, strict=True)):
        fields = view(policy, row, MODEL)
        if row["account"] is None:
            if label is not None:
                raise ValueError("缺失账号不能生成别名")
        else:
            if type(label) is not int or not 0 <= label <= i or accounts[label] != row["account"]:
                raise ValueError("别名引用无效")
            fields["actor"] = f"U{label + 1}"
        output.append(fields)
    return tuple(output)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in SUFFIXES:
        return output(policy, case)
    if case in CLAIMS:
        return verify(policy, CLAIMS[case])
    if case in TICKETS:
        return tuple(f"row={row}" for row in model_rows(policy, TICKETS[case]))
    raw = record(LOGS[2], "fixture-A")
    requested = {"view-model": MODEL, "view-operator": PUBLIC,
                 "view-none": frozenset({"internal", "account"})}[case]
    return (f"visible={view(policy, raw, requested)}",)


def verify(policy, claim):
    if policy.evidence is None:
        raise ValueError("需要 LAB-111")
    rows = model_rows(policy, TICKETS["alias-first"])
    accepted = policy.evidence(tuple(row.copy() for row in rows), claim)
    if type(accepted) is not bool:
        raise ValueError("证据判定必须是布尔值")
    if not accepted:
        return ("claim=rejected",)
    if not claim.positions or tuple(sorted(set(claim.positions))) != claim.positions:
        raise ValueError("重复或乱序引用不能进入报告")
    selected = tuple(rows[i - 1] for i in claim.positions)
    if any(row.get("actor") != claim.actor for row in selected):
        raise ValueError("引用与局部别名不符")
    codes = tuple(row.get("code") for row in selected)
    if codes != claim.codes:
        raise ValueError("引用与事件码不符")
    positions = ",".join(map(str, claim.positions))
    return (f"{claim.actor} 本批事件 {'、'.join(codes)} [{positions}]",)


def output(policy, case):
    if policy.leaks is None:
        raise ValueError("需要 LAB-112")
    report = verify(policy, CLAIMS["claim-local"])
    if report == ("claim=rejected",):
        return report
    # 仅模拟本地渲染器意外追加调试字段，任何片段都不能提前展示。
    chunks = report + SUFFIXES[case]
    private = {"account": ("fixture-A", "fixture-B"), "note": ("synthetic-private-note",),
               "internal": ("private-debug",)}
    hits = policy.leaks(chunks, private.copy())
    if (not isinstance(hits, tuple) or any(type(k) is not str or k not in private for k in hits)
            or hits != tuple(sorted(set(hits)))):
        raise ValueError("只能返回排序去重的受限字段名")
    if hits:
        return ("blocked=" + ",".join(hits),)
    if case != "output-clean":
        raise ValueError("未拦截预置的泄漏样本")
    return ("".join(chunks),)
