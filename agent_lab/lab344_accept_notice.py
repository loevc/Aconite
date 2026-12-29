"""LAB-344 接收端重启后，如何判断重发的通知是否已入队？

调用方已在 db 开启 BEGIN IMMEDIATE，持有写事务，提交成功后才发回执。
通知来自可信的内部调度器。表结构见 notice_inbox.prepare。只使用原连接和
参数化 SQL 操作 notices，不结束事务，不吞掉 SQLite 异常。

以 (batch_id, token) 为幂等键。首次接收时，将通知的全部字段写入一条
done=0 的待处理记录，返回 "new"。已存在时，比较原通知中的 tenant、
viewer、ticket、epoch、version、seen、status。全部相同返回 "duplicate"，
任意不同则抛 ValueError。两种情况均不得写入，尤其不能把已完成的 done=1
重置为 0。seen 在此属于原消息快照，重试时不使用窗口最新的阅读进度。

提示：类比 Java 消息消费者的本地收件箱，同一行兼任待处理任务和去重凭据。
复盘：如果完成任务就删行，迟到的重投会怎样？这里能否保证外部副作用只发生一次？
"""

import sqlite3
from contextlib import closing
from dataclasses import replace

from .notice_inbox import ROW, SAMPLE, prepare, receive, rows
from .page_inbox import inbox
from .subscription_queue import SweepNotice

HOOK = "accept_notice"


def solve(db: sqlite3.Connection, notice: SweepNotice) -> str:
    raise NotImplementedError("TODO LAB-344")


def check():
    with inbox() as path:
        prepare(path)
        with closing(sqlite3.connect(path)) as db:
            db.execute("BEGIN IMMEDIATE")
            assert solve(db, SAMPLE) == "new" and db.in_transaction
            db.rollback()
        assert rows(path) == []
        assert receive(path, solve, SAMPLE) == "new"
        assert rows(path) == [ROW]
        assert receive(path, solve, SAMPLE) == "duplicate"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("UPDATE notices SET done=1")
        assert receive(path, solve, SAMPLE) == "duplicate"
        window = SAMPLE.window
        sub = window.sub
        changes = (replace(sub, seen=1), replace(sub, epoch=4), replace(sub, version=8),
                   replace(sub, who=replace(sub.who, viewer="乙")),
                   replace(sub, who=replace(sub.who, tenant="南")),
                   replace(sub, who=replace(sub.who, ticket="T8")))
        conflicts = [replace(SAMPLE, window=replace(window, sub=item)) for item in changes]
        conflicts.append(replace(SAMPLE, status="reset"))
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            for notice in conflicts:
                try:
                    solve(db, notice)
                except ValueError:
                    assert db.in_transaction and db.total_changes == 0
                else:
                    raise AssertionError("同键不同内容必须拒绝")
        assert rows(path) == [ROW[:-1] + (1,)]
        other = replace(SAMPLE, window=replace(window, token="B'2"))
        later = replace(SAMPLE, batch_id="round-8/2")
        for notice in (other, later):
            assert receive(path, solve, notice) == "new"
            assert receive(path, solve, notice) == "duplicate"
        assert rows(path) == [ROW[:-1] + (1,), (ROW[0], "B'2", *ROW[2:]), ("round-8/2", *ROW[1:])]
