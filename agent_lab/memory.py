"""演练跨工单的记忆读取。历史笔记独立于本次工具观察。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Note:
    key: str
    user: str
    session: str
    text: str


@dataclass(frozen=True)
class Citation:
    key: str
    quote: str


ARCHIVE = (
    Note("m1", "lin", "db", "disk quota"),
    Note("m2", "yan", "db", "disk logs timeout"),
    Note("m3", "lin", "web", "disk logs"),
    Note("m4", "lin", "db", "logs disk busy"),
    Note("m5", "lin", "db", "status running"),
)


def recall(policy, user: str, session: str) -> tuple[Note, ...]:
    """运行时从可信归档按返回的 ID 取原文，拒绝越界或重复 ID。"""
    if policy.visible is None:
        raise ValueError("记忆场景需要先完成 LAB-08")
    keys = policy.visible(ARCHIVE, user, session)
    if type(keys) is not tuple or any(type(key) is not str for key in keys):
        raise ValueError("记忆策略应返回 ID 元组")
    if len(keys) != len(set(keys)):
        raise ValueError("重复的记忆 ID")
    by_id = {note.key: note for note in ARCHIVE}
    selected = []
    for key in keys:
        note = by_id.get(key)
        if note is None or (note.user, note.session) != (user, session):
            raise ValueError("拒绝读取未知或越界的记忆")
        selected.append(note)
    return tuple(selected)


def search(policy, user: str, session: str, query: str, k: int) -> tuple[Note, ...]:
    """排序器只接触已获准的候选，返回 ID 仍需复核。"""
    candidates = recall(policy, user, session)
    if policy.rank is None:
        raise ValueError("排序场景需要先完成 LAB-09")
    keys = policy.rank(candidates, query, k)
    allowed = {note.key: note for note in candidates}
    if (type(keys) is not tuple or len(keys) > k
            or any(type(key) is not str or key not in allowed for key in keys)
            or len(set(keys)) != len(keys)):
        raise ValueError("排序结果越界或重复")
    return tuple(allowed[key] for key in keys)


def render_quotes(policy, notes: tuple[Note, ...], claims: tuple[Citation, ...]) -> str:
    """拒绝时不透传模型的原始摘录。"""
    if policy.cite is None:
        raise ValueError("引用场景需要先完成 LAB-10")
    if policy.cite(notes, claims) is not True:
        return "引用被拒绝"
    return "\n".join(f"[{item.key}] {item.quote}" for item in claims)
