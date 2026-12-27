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


@dataclass(frozen=True)
class Selection:
    revision: int
    keys: tuple[str, ...]


@dataclass(frozen=True)
class Snapshot:
    changes: tuple[Change, ...]
    readable: frozenset[str]


# 模拟权威存储的读取权限。检索索引可能比它旧。
SNAPSHOTS = (
    Snapshot(START, frozenset(("summary-v1", "table", "lang"))),
    Snapshot(START + (FORGET,), frozenset(("lang",))),
    Snapshot(START + (FORGET, AGAIN), frozenset(("summary-v3", "short", "lang"))),
)
BODY = {"summary-v1": "用中文和表格回答", "table": "偏好表格", "lang": "用中文回答",
        "summary-v3": "用中文短段落回答", "short": "偏好短段落"}
RACES = {
    "attach-stable": (0, 1),
    "attach-forget": (1, 1),
    "attach-again": (2, 2),
    "attach-exhaust": (2, 1),
    "attach-once": (1, 0),
}
CASES.update({name: (251, 252, 253) for name in RACES})
CASES["attach-demo"] = ()


class Store:
    def __init__(self, changes):
        self.revision = 0
        self.changes = changes
        self.context = None
        self.trace = []

    def commit(self, choice):
        if self.context is not None:
            raise ValueError("不能重复写入上下文")
        if self.revision < self.changes:
            self.revision += 1
        if choice.revision != self.revision:
            self.trace.append(f"stale {choice.revision}->{self.revision}")
            return False
        if not set(choice.keys) <= SNAPSHOTS[self.revision].readable:
            raise ValueError("存储拒绝读取失效记忆")
        self.context = tuple(BODY[key] for key in choice.keys)
        self.trace.append(f"attached revision={self.revision}")
        return True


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


def run_attach(policy, changes, retries):
    if policy.attach_memory is None:
        raise ValueError("需要 LAB-253")
    store = Store(changes)
    pending = None
    attempts = 0

    def prepare():
        nonlocal pending, attempts
        if pending is not None or store.context is not None or attempts > retries:
            raise ValueError("检索顺序或预算错误")
        attempts += 1
        snapshot = SNAPSHOTS[store.revision]
        pending = Selection(store.revision, select(policy, snapshot.changes, INDEX, 2))
        return pending

    def commit(choice):
        nonlocal pending
        if pending is None or choice != pending:
            raise ValueError("不得改写检索结果")
        pending = None
        return store.commit(choice)

    result = policy.attach_memory(retries, prepare, commit)
    if pending is not None or result is not (store.context is not None):
        raise ValueError("策略返回值与上下文不一致")
    if not result and attempts != retries + 1:
        raise ValueError("尚未用尽检索机会")
    return (*store.trace, *(store.context or ("不附加偏好",)))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "attach-demo":
        store = Store(1)
        store.commit(Selection(0, ("summary-v1",)))
        store.commit(Selection(1, ("lang",)))
        return (*store.trace, *store.context)
    if case in RACES:
        return run_attach(policy, *RACES[case])
    if case in SEARCHES:
        history, hits, limit = SEARCHES[case]
        keys = select(policy, HISTORIES[history], hits, limit)
        return ("selected=" + (",".join(keys) or "-"),)
    if case == "forget-demo":
        return ("用户：记住我偏好表格，用中文回答。", "用户：忘掉表格偏好。",
                "副本：延迟送达第一条偏好。", "用户：以后请记住我喜欢短段落。")
    current = heads(policy, HISTORIES[case])
    return tuple(f"{slot}@{h.version} {h.source or 'forgotten'}" for slot, h in sorted(current.items())) or ("empty",)
