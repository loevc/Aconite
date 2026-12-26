"""演练跨工单的记忆读取。历史笔记独立于本次工具观察。"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Note:
    key: str
    user: str
    session: str
    text: str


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
