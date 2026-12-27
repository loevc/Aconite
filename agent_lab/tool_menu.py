"""给只读诊断模型生成精简工具目录，使用自定义 JSON 格式与 UTF-8 字节预算。"""

from dataclasses import dataclass
import json

from .runtime import Policies


@dataclass(frozen=True)
class Definition:
    description: str
    refs: tuple[str, ...] = ()


DEFS = {"host": Definition("目标主机"), "scope": Definition("工单范围", ("host",)),
        "window": Definition("日志时间窗", ("scope",)), "volume": Definition("磁盘卷", ("scope",))}
ROOTS = {"status": ("scope",), "logs": ("window",), "disk": ("volume",),
         "snapshot": ("window", "volume")}
SELECTIONS = {"schema-status": ("status",), "schema-pair": ("logs", "disk"),
              "schema-snapshot": ("snapshot",)}
CASES = {case: (169,) for case in SELECTIONS}
CASES["schema-demo"] = ()


@dataclass(frozen=True)
class Goal:
    needs: frozenset[str]
    weight: int


@dataclass(frozen=True)
class Score:
    normal: int
    worst: int


OFFERS = {"status": frozenset({"state"}), "logs": frozenset({"alert"}),
          "disk": frozenset({"usage"}), "snapshot": frozenset({"alert", "usage"})}
GOALS = (Goal(OFFERS["status"], 2), Goal(OFFERS["logs"], 3), Goal(OFFERS["disk"], 4),
         Goal(OFFERS["snapshot"], 5))
FAILURES = {"loss-single": ("snapshot",), "loss-pair": ("logs", "disk"),
            "loss-backup": ("logs", "disk", "snapshot")}
CASES.update({case: (170,) for case in FAILURES})


def score(policy, names):
    if policy.menu_score is None:
        raise ValueError("需要 LAB-170")
    value = policy.menu_score({name: OFFERS[name] for name in names}, GOALS)
    if (not isinstance(value, Score) or type(value.normal) is not int or type(value.worst) is not int
            or not 0 <= value.worst <= value.normal <= sum(goal.weight for goal in GOALS)):
        raise ValueError("请检查正常分数和单工具失效后的最低分")
    return value


def render(names, refs):
    body = {"tools": {name: ROOTS[name] for name in names},
            "defs": {key: [DEFS[key].description, DEFS[key].refs] for key in refs}}
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def menu(policy, names):
    if policy.schema_refs is None:
        raise ValueError("需要 LAB-169")
    roots = tuple(key for name in names for key in ROOTS[name])
    refs = policy.schema_refs(roots, DEFS.copy())
    if (not isinstance(refs, tuple) or any(type(k) is not str or k not in DEFS for k in refs)
            or tuple(sorted(set(refs))) != refs or not set(roots) <= set(refs)
            or any(not set(DEFS[k].refs) <= set(refs) for k in refs)):
        raise ValueError("目录中存在无效或未解析的引用")
    return render(names, refs)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in FAILURES:
        result = score(policy, FAILURES[case])
        return (f"normal={result.normal} worst={result.worst}",)
    if case == "schema-demo":
        return tuple(f"{name} -> {', '.join(keys)}" for name, keys in ROOTS.items()) + tuple(
            f"{k} -> {', '.join(d.refs) or '-'}" for k, d in DEFS.items())
    text = menu(policy, SELECTIONS[case])
    return (text, f"bytes={len(text.encode('utf-8'))}")
