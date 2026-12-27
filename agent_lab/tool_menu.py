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
    if case == "schema-demo":
        return tuple(f"{name} -> {', '.join(keys)}" for name, keys in ROOTS.items()) + tuple(
            f"{k} -> {', '.join(d.refs) or '-'}" for k, d in DEFS.items())
    text = menu(policy, SELECTIONS[case])
    return (text, f"bytes={len(text.encode('utf-8'))}")
