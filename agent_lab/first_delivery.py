"""一次性子进程。首次投递到新的接收端数据库，提交后退出，不确认发件箱。"""

from pathlib import Path
import sqlite3
import sys
from contextlib import closing


def deliver_once(source: Path, receiver: Path):
    receiver.touch(exist_ok=False)
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as db:
        row = db.execute("""
            SELECT ticket, version, body, refs, generation
            FROM reports JOIN outbox USING (ticket, version)
            WHERE ticket = 'DB-7' AND version = 1 AND owner = 'A' AND sent = 0
        """).fetchone()
    if row is None:
        raise ValueError("缺少发送者 A 的已提交租约")
    with closing(sqlite3.connect(receiver)) as inbox, inbox:
        inbox.execute("""CREATE TABLE received (
            ticket TEXT, version INTEGER, body TEXT, refs TEXT, attempt INTEGER,
            PRIMARY KEY(ticket, version))""")
        inbox.execute("INSERT INTO received VALUES (?, ?, ?, ?, ?)", row)


if __name__ == "__main__":
    deliver_once(Path(sys.argv[1]), Path(sys.argv[2]))
