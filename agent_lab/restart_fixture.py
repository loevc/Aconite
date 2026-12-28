"""LAB-322 的隔离写入进程。只接收父进程创建的练习库。"""

import os
import sqlite3
import sys
from dataclasses import astuple

from .evidence_journal import PROBE_INTENT, PROBE_RESULT

CRASH = 23


def create_staged(db):
    db.execute("""CREATE TABLE staged_replies(
        run_id TEXT NOT NULL, seq INTEGER NOT NULL, token TEXT NOT NULL,
        tool TEXT NOT NULL, cost INTEGER NOT NULL, opened INTEGER NOT NULL,
        ended INTEGER NOT NULL, kind TEXT NOT NULL, PRIMARY KEY(run_id, seq))""")


def simulate(path, point):
    db = sqlite3.connect(path)
    ticket, reply = PROBE_INTENT, PROBE_RESULT
    values = (*astuple(ticket), reply.ended, reply.kind)
    db.execute("INSERT INTO staged_replies VALUES (?,?,?,?,?,?,?,?)", values)
    if point == "before-stage":
        os._exit(CRASH)
    db.commit()
    db.execute("BEGIN IMMEDIATE")
    db.execute("INSERT INTO settlements VALUES (?,?,?,?,?,?,?)",
               (ticket.run_id, ticket.seq, ticket.tool, 1, reply.ended, "ok", reply.kind))
    db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)", values)
    db.execute("DELETE FROM intents WHERE run_id=? AND token=?", (ticket.run_id, ticket.token))
    db.execute("DELETE FROM staged_replies WHERE run_id=? AND seq=?", (ticket.run_id, ticket.seq))
    if point == "after-commit":
        db.commit()
    # 故意绕开正常退出清理，验证下一连接实际能读到哪些行。
    os._exit(CRASH)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("before-stage", "during-commit", "after-commit"):
        raise SystemExit(2)
    simulate(sys.argv[1], sys.argv[2])
