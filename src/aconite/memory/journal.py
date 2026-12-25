"""ACN-009 原文与派生事实分开保存，提取失败仍可按消息 ID 重新处理。"""

from dataclasses import dataclass
from pathlib import Path

from ..facts import Fact, supported
from .events import Events


@dataclass(frozen=True)
class Record:
    message_id: int
    position: int
    fact: Fact

    @property
    def ref(self) -> str:
        return f"{self.message_id}.{self.position}"


class Journal(Events):
    def __init__(self, path: Path | str, owner: str):
        super().__init__(path, owner)
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS facts (
                message_id INTEGER NOT NULL REFERENCES messages(id),
                position INTEGER NOT NULL, kind TEXT NOT NULL,
                item TEXT NOT NULL, evidence TEXT NOT NULL,
                PRIMARY KEY (message_id, position)
            )
        """)

    def project(self, message_id: int, facts: list[Fact]) -> None:
        """再次从数据库读取原文核对，调用方传入的 ID 和事实可能错配。"""
        source = self.source(message_id)
        if facts != supported(source.text):
            raise ValueError("事实与原文不符")
        # 同一规则下重复投影保持幂等。规则升级时需设计显式的重建或版本迁移。
        with self._db:
            self._db.executemany("""
                INSERT INTO facts(message_id,position,kind,item,evidence)
                VALUES(?,?,?,?,?) ON CONFLICT(message_id,position) DO NOTHING
            """, [(message_id, i, f.kind, f.item, f.evidence) for i, f in enumerate(facts)])

    def records(self) -> list[Record]:
        """以来源顺序返回，避免按异步提取完成时间排序。"""
        rows = self._db.execute("""
            SELECT f.message_id,f.position,f.kind,f.item,f.evidence
            FROM facts f JOIN messages m ON f.message_id=m.id
            WHERE m.owner=? ORDER BY f.message_id,f.position
        """, (self._owner,))
        return [Record(mid, pos, Fact(kind, item, clause))
                for mid, pos, kind, item, clause in rows]
