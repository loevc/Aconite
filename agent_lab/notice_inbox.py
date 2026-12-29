"""用固定通知重现接收进程在提交前后退出的两种数据库状态。"""

import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

from .answer_signals import READER, Subscription
from .page_inbox import inbox
from .subscription_queue import SubscriptionWindow, SweepNotice

SAMPLE = SweepNotice("round-8/1", SubscriptionWindow("A", Subscription(READER, 3, 7, 0)), "changed")
ROW = ("round-8/1", "A", "北", "甲", "T7", 3, 7, 0, "changed", 0)
EXIT_POINT = 43


def prepare(path):
    with closing(sqlite3.connect(path)) as db:
        db.execute("""CREATE TABLE notices(
            batch_id TEXT NOT NULL, token TEXT NOT NULL,
            tenant TEXT NOT NULL, viewer TEXT NOT NULL, ticket TEXT NOT NULL,
            epoch INTEGER NOT NULL, version INTEGER NOT NULL, seen INTEGER NOT NULL,
            status TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0,1)),
            PRIMARY KEY(batch_id, token))""")


def crash_writer(path, phase):
    result = subprocess.run([sys.executable, "-m", "agent_lab.notice_inbox", str(path), phase],
                            cwd=Path(__file__).resolve().parents[1], timeout=15, check=False)
    if result.returncode != EXIT_POINT:
        raise RuntimeError(f"接收进程未到达断点，退出码 {result.returncode}")


def rows(path):
    with closing(sqlite3.connect(path)) as db:
        return db.execute("SELECT * FROM notices ORDER BY batch_id, token").fetchall()


def receive(path, accept, notice):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        result = accept(db, notice)
        if not db.in_transaction:
            raise ValueError("接收事务由调用方提交")
        if (result, db.total_changes) not in (("new", 1), ("duplicate", 0)):
            raise ValueError("首次入队只写一行，重复投递不得改写")
        return result


def receipt_scene(policy, case):
    if case == "trace-receipt-demo":
        return ("同一条通知两次都没有收到回执。一次接收端在提交前退出，另一次在提交后退出。",
                "重启后重发，两次各应新增几条待处理记录？")
    if policy.accept_notice is None:
        raise ValueError("需要 LAB-344")
    flow = case == "trace-receipt-flow"
    if flow and policy.deliver_notices is None:
        raise ValueError("需要 LAB-343")
    phase = "before" if case == "trace-receipt-before" else "after"
    with inbox() as path:
        prepare(path)
        outcomes = []

        def send(notice):
            if notice != SAMPLE:
                raise ValueError("重试不得改变通知内容")
            if not outcomes:
                crash_writer(path, phase)
                outcomes.append("timeout")
                raise TimeoutError("接收进程退出")
            outcomes.append(receive(path, policy.accept_notice, notice))
            return True

        if flow:
            retry = policy.deliver_notices((SAMPLE,), (SAMPLE.window,), send)
            if retry != (SAMPLE,) or outcomes != ["timeout"]:
                raise ValueError("回执丢失，保留原通知等待重试")
            if policy.deliver_notices(retry, (SAMPLE.window,), send) != ():
                raise ValueError("重复通知确认后应停止重试")
        else:
            crash_writer(path, phase)
            outcomes.append("timeout")
            send(SAMPLE)
        expected = "new" if phase == "before" else "duplicate"
        if outcomes != ["timeout", expected] or rows(path) != [ROW]:
            raise ValueError("检查提交断点、重试结果和收件箱内容")
        return (f"重启后重投结果 {expected}，收件箱中只有一条待处理通知。",)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("before", "after"):
        raise SystemExit(2)
    conn = sqlite3.connect(sys.argv[1])
    conn.execute("BEGIN IMMEDIATE")
    conn.execute("INSERT INTO notices VALUES (?,?,?,?,?,?,?,?,?,?)", ROW)
    if sys.argv[2] == "after":
        conn.commit()
    os._exit(EXIT_POINT)
