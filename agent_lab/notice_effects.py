"""独立的 SQLite 文件模拟支持幂等键的下游唤醒服务。"""

import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

from .notice_inbox import ROW, SAMPLE, prepare, receive, rows
from .page_inbox import inbox

KEY = ROW[:2]
EXIT_POINT = 45


def seed(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("INSERT INTO notices VALUES (?,?,?,?,?,?,?,?,?,?)", ROW)


def wake(path, key, status):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS effects(
            batch_id TEXT, token TEXT, status TEXT NOT NULL, PRIMARY KEY(batch_id, token))""")
        db.execute("INSERT INTO effects VALUES (?,?,?) ON CONFLICT(batch_id,token) DO NOTHING",
                   (*key, status))
        stored = db.execute("SELECT status FROM effects WHERE batch_id=? AND token=?", key).fetchone()
        if stored != (status,):
            raise ValueError("同一个唤醒键不能改变状态")
        return db.total_changes


def crash_after_wake(path):
    child = subprocess.run([sys.executable, "-m", "agent_lab.notice_effects", str(path)],
                           cwd=Path(__file__).resolve().parents[1], timeout=15, check=False)
    if child.returncode != EXIT_POINT:
        raise RuntimeError(f"下游写入未到达断点，退出码 {child.returncode}")


def effect_scene(policy, case):
    if case == "trace-effect-demo":
        return ("下游已写入唤醒记录，执行进程在更新收件箱 done 前退出。",
                "本地仍显示待处理。重试时，调用次数与下游实际新增记录数各是多少？")
    if policy.execute_notice is None:
        raise ValueError("需要 LAB-345")
    flow = case == "trace-effect-flow"
    race = case == "trace-effect-race"
    if flow and policy.accept_notice is None:
        raise ValueError("需要 LAB-344")
    with inbox() as path:
        prepare(path)
        if flow:
            if receive(path, policy.accept_notice, SAMPLE) != "new":
                raise ValueError("首次通知应入队")
        else:
            seed(path)
        remote = path.with_name("effects.sqlite")
        if not race:
            crash_after_wake(remote)
        writes = []

        def run():
            with closing(sqlite3.connect(path, isolation_level=None, timeout=0)) as db:
                def invoke(key, status):
                    if db.in_transaction or rows(path) != [ROW] or (key, status) != (KEY, SAMPLE.status):
                        raise ValueError("调用下游前必须释放事务，保留原键和待处理状态")
                    writes.append(wake(remote, key, status))
                    if race and len(writes) == 1:
                        if run() != "applied":
                            raise ValueError("第二个执行者应先完成确认")
                    return True

                outcome = policy.execute_notice(db, KEY, invoke)
                if db.in_transaction or db.total_changes != int(outcome == "applied"):
                    raise ValueError("只有首次确认允许更新一行")
                return outcome

        if run() != ("done" if race else "applied") or run() != "done":
            raise ValueError("检查已完成、首次确认和并发确认的返回值")
        if flow and receive(path, policy.accept_notice, SAMPLE) != "duplicate":
            raise ValueError("迟到的重投不能重置已完成任务")
        if writes != ([1, 0] if race else [0]) or rows(path) != [ROW[:-1] + (1,)]:
            raise ValueError("检查重试的幂等键和完成标记")
        return ("两个连接交错确认。" if race else "下游提交后进程退出，重试沿用原键。",
                "两次下游调用，只新增一条唤醒记录。本地已确认完成。")


if __name__ == "__main__":
    if len(sys.argv) != 2 or wake(sys.argv[1], KEY, SAMPLE.status) != 1:
        raise SystemExit(2)
    os._exit(EXIT_POINT)
