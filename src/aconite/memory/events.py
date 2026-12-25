"""ACN-008 会话窗口可以丢弃旧消息，事实追溯需要独立的原文记录。"""

import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Message:
    id: int
    session: str
    text: str


class Events:
    """每个实例绑定一个由应用确认的用户。只追加用户自述，避免把模型回答写成事实。"""

    def __init__(self, path: Path | str, owner: str):
        if not owner.strip():
            raise ValueError("缺少用户")
        self._owner = owner
        self._db = sqlite3.connect(path)
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY, owner TEXT NOT NULL,
                session TEXT NOT NULL, body TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS message_history ON messages(owner, session, id);
        """)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self._db.close()

    def append(self, session: str, text: str) -> Message:
        if not session.strip() or not text.strip():
            raise ValueError("会话和消息不能为空")
        # 由数据库分配来源 ID。单机提交顺序只表示接收顺序，不代表现实发生时间。
        with self._db:
            row = self._db.execute(
                "INSERT INTO messages(owner,session,body) VALUES(?,?,?)",
                (self._owner, session, text),
            )
        return Message(row.lastrowid, session, text)

    def history(self, session: str) -> list[Message]:
        rows = self._db.execute(
            "SELECT id,session,body FROM messages WHERE owner=? AND session=? ORDER BY id",
            (self._owner, session),
        )
        return [Message(*row) for row in rows]

    def source(self, message_id: int) -> Message:
        # 知道别人的消息编号也不能跨用户取回内容。
        row = self._db.execute(
            "SELECT id,session,body FROM messages WHERE owner=? AND id=?",
            (self._owner, message_id),
        ).fetchone()
        if row is None:
            raise LookupError("找不到可见的来源")
        return Message(*row)
