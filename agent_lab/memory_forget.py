"""用户偏好记忆的离线版本演练。策略只处理元数据，正文由运行时保管。"""

from dataclasses import dataclass, replace

from .runtime import Policies


@dataclass(frozen=True)
class Owner:
    tenant: str
    user: str


@dataclass(frozen=True)
class Change:
    owner: Owner
    slot: str
    version: int
    source: str | None


@dataclass(frozen=True)
class Head:
    version: int
    source: str | None


LIN = Owner("ops", "lin")
STYLE = Change(LIN, "style", 1, "m1")
LANG = Change(LIN, "language", 1, "m2")
FORGET = Change(LIN, "style", 2, None)
AGAIN = Change(LIN, "style", 3, "m3")
OTHER = replace(STYLE, owner=Owner("lab", "lin"), version=9, source="outside")
START = (STYLE, LANG, OTHER)
HISTORIES = {
    "forget-before": START,
    "forget-late": (FORGET, *START, STYLE),
    "forget-again": (AGAIN, *START, FORGET),
    "forget-clash": (*START, FORGET, replace(FORGET, source="m9")),
    "forget-foreign": (OTHER,),
}
CASES = {name: (251,) for name in HISTORIES}
CASES["forget-demo"] = ()


def heads(policy, changes):
    if policy.memory_heads is None:
        raise ValueError("需要 LAB-251")
    return policy.memory_heads(LIN, changes)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "forget-demo":
        return ("用户：记住我偏好表格，用中文回答。", "用户：忘掉表格偏好。",
                "副本：延迟送达第一条偏好。", "用户：以后请记住我喜欢短段落。")
    current = heads(policy, HISTORIES[case])
    return tuple(f"{slot}@{h.version} {h.source or 'forgotten'}" for slot, h in sorted(current.items())) or ("empty",)
