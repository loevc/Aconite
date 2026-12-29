"""LAB-337 在临时 SQLite 库中演示跨进程变化序号。"""

import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import astuple
from pathlib import Path

from .answer_delivery import AnswerSignal, Audience, create_audiences, create_payloads
from .page_inbox import inbox

WRITER_EXIT = 37
READER = Audience("北", "甲", "T7")


def prepare(path):
    with closing(sqlite3.connect(path)) as db, db:
        create_audiences(db)
        create_payloads(db)
        db.execute("""CREATE TABLE answer_changes(
            tenant TEXT, viewer TEXT, ticket TEXT, revision INTEGER NOT NULL,
            PRIMARY KEY(tenant, viewer, ticket))""")
        for viewer in ("甲", "乙"):
            db.execute("INSERT INTO answer_grants VALUES ('北',?,'T7',3,7,1)", (viewer,))
            db.execute("INSERT INTO answer_changes VALUES ('北',?,'T7',0)", (viewer,))
        db.execute("""CREATE TRIGGER signal_payload AFTER INSERT ON answer_payloads BEGIN
            UPDATE answer_changes SET revision=revision+1 WHERE (tenant,viewer,ticket) IN
            (SELECT tenant,viewer,ticket FROM answer_index WHERE entry=NEW.entry);
            END""")
        db.execute("""CREATE TRIGGER signal_grant AFTER UPDATE OF epoch,version,enabled ON answer_grants
            WHEN OLD.epoch!=NEW.epoch OR OLD.version!=NEW.version OR OLD.enabled!=NEW.enabled BEGIN
            UPDATE answer_changes SET revision=revision+1
            WHERE tenant=NEW.tenant AND viewer=NEW.viewer AND ticket=NEW.ticket;
            END""")


def write_fixture(path, mode):
    db = sqlite3.connect(path)
    db.execute("BEGIN IMMEDIATE")
    if mode == "revoke":
        db.execute("UPDATE answer_grants SET enabled=0 WHERE viewer='甲'")
    else:
        viewer = "乙" if mode == "other" else "甲"
        db.execute("INSERT INTO answer_index VALUES (91,'北',?,'T7',3,7)", (viewer,))
        db.execute("INSERT INTO answer_payloads VALUES (91,'symptom','[8]')")
    if mode != "rollback":
        db.commit()
    # 专用写入子进程在发送进程内通知之前退出。
    os._exit(WRITER_EXIT)


def run_writer(path, mode):
    result = subprocess.run([sys.executable, "-m", "agent_lab.answer_signals", str(path), mode],
                            cwd=Path(__file__).resolve().parents[1], timeout=15, check=False)
    if result.returncode != WRITER_EXIT:
        raise RuntimeError(f"写入进程未到达预期断点，退出码 {result.returncode}")


def revision(path, who):
    with closing(sqlite3.connect(path)) as db:
        return db.execute("SELECT revision FROM answer_changes WHERE tenant=? AND viewer=? AND ticket=?",
                          astuple(who)).fetchone()[0]


def signal_scene(policy, case):
    mode = case.removeprefix("trace-signal-")
    signal = AnswerSignal()
    with inbox() as path:
        prepare(path)
        if mode == "demo":
            run_writer(path, "flow")
            return (f"写入进程提交后退出。本地序号 {signal.revision()}，甲的持久序号 {revision(path, READER)}。",
                    "本地等待超时后，应从哪里判断是否需要重新查询？")
        if policy.durable_wait is None:
            raise ValueError("需要 LAB-337")
        events = []

        def local():
            events.append("本地")
            return signal.revision()

        def durable():
            events.append("磁盘")
            return revision(path, READER)

        def pause(seen):
            if seen != 0 or events != ["本地", "磁盘"]:
                raise ValueError("先记录本地序号，再检查持久序号")
            events.append("等待")
            run_writer(path, mode)
            return signal.wait_after(seen, 0)

        def wait_after(seen):
            if seen != 0 or events:
                raise ValueError("只能等待一次初始版本")
            return policy.durable_wait(seen, local, durable, pause)

        if mode in ("rollback", "other"):
            if wait_after(0) is not False:
                raise ValueError("回滚或其他读者的变更不应唤醒当前请求")
            line = "没有当前读者的已提交变化"
        else:
            if policy.await_answer is None or (mode == "flow" and policy.audience_answer is None):
                raise ValueError("需要 LAB-336，读取正文还需 LAB-331")
            probes = []

            def probe():
                probes.append(1)
                with closing(sqlite3.connect(path)) as db, db:
                    db.execute("PRAGMA query_only=ON")
                    db.execute("BEGIN")
                    if not db.execute("SELECT enabled FROM answer_grants WHERE viewer='甲'").fetchone()[0]:
                        return "unavailable", None
                    if mode == "revoke":
                        return "pending", None

                    def load(entry):
                        label, raw = db.execute("SELECT label,refs FROM answer_payloads WHERE entry=?", (entry,)).fetchone()
                        return label, tuple(json.loads(raw))

                    answer = policy.audience_answer(db, READER, 3, 7, load)
                    return ("answered", answer) if answer else ("pending", None)

            outcome = policy.await_answer(2, lambda: revision(path, READER), probe, wait_after)
            expected = ("unavailable", None) if mode == "revoke" else ("answered", ("symptom", (8,)))
            if outcome != expected or len(probes) != 2:
                raise ValueError("变化后必须重新查询并核对权限")
            line = f"第二次查询返回 {outcome[0]}"
        if events != ["本地", "磁盘", "等待", "磁盘"]:
            raise ValueError("本地超时后仍需重新读取持久序号")
        return (" → ".join(events), line)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("flow", "other", "rollback", "revoke"):
        raise SystemExit(2)
    write_fixture(sys.argv[1], sys.argv[2])
