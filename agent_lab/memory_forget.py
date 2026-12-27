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


@dataclass(frozen=True)
class Hit:
    key: str
    owner: Owner
    refs: tuple[Change, ...]


MIXED = Hit("summary-v1", LIN, (STYLE, LANG))
FRESH = Hit("summary-v3", LIN, (AGAIN, LANG))
LANGUAGE = Hit("lang", LIN, (LANG,))
TABLE = Hit("table", LIN, (STYLE,))
SHORT = Hit("short", LIN, (AGAIN,))
FOREIGN = Hit("external", OTHER.owner, (OTHER,))
INDEX = (FOREIGN, MIXED, FRESH, LANGUAGE, TABLE, SHORT)
SEARCHES = {
    "recall-original": ("forget-before", INDEX, 2),
    "recall-forgotten": ("forget-late", INDEX, 2),
    "recall-replaced": ("forget-again", INDEX, 2),
    "recall-overlap": ("forget-before", (LANGUAGE, MIXED, TABLE), 2),
    "recall-empty": ("forget-again", INDEX, 0),
}
CASES.update({name: (251, 252) for name in SEARCHES})


def heads(policy, changes):
    if policy.memory_heads is None:
        raise ValueError("需要 LAB-251")
    return policy.memory_heads(LIN, changes)


def select(policy, changes, hits, limit):
    if policy.memory_hits is None:
        raise ValueError("需要 LAB-252")
    current = heads(policy, changes)
    keys = policy.memory_hits(LIN, current.copy(), hits, limit)
    local = {h.key for h in hits if h.owner == LIN}
    if (not isinstance(keys, tuple) or len(keys) > limit or len(set(keys)) != len(keys)
            or not set(keys) <= local):
        raise ValueError("记忆编号重复、越界或超出数量限制")
    return keys


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in SEARCHES:
        history, hits, limit = SEARCHES[case]
        keys = select(policy, HISTORIES[history], hits, limit)
        return ("selected=" + (",".join(keys) or "-"),)
    if case == "forget-demo":
        return ("用户：记住我偏好表格，用中文回答。", "用户：忘掉表格偏好。",
                "副本：延迟送达第一条偏好。", "用户：以后请记住我喜欢短段落。")
    current = heads(policy, HISTORIES[case])
    return tuple(f"{slot}@{h.version} {h.source or 'forgotten'}" for slot, h in sorted(current.items())) or ("empty",)
