"""接收方用同一个 SQLite 文件保存本地授权与已收录的报告页。"""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from threading import Barrier

from .page_inbox import inbox
from .read_outbox import GRANT


CASES = {"receive-demo": (), "receive-revoke": (297,), "receive-repeat": (297,),
         "receive-race": (297,), "receive-flow": (296, 297)}
SENT = replace(GRANT, expires=20)


def create_receiver(db):
    db.execute("""CREATE TABLE grants(
        recipient TEXT NOT NULL, menu_id TEXT NOT NULL, message_id TEXT NOT NULL,
        delivery TEXT NOT NULL, revision INTEGER NOT NULL, total INTEGER NOT NULL,
        next_page INTEGER NOT NULL, epoch INTEGER NOT NULL, expires INTEGER NOT NULL,
        PRIMARY KEY(recipient, menu_id, message_id))""")
    db.execute("""CREATE TABLE received(
        recipient TEXT NOT NULL, menu_id TEXT NOT NULL, message_id TEXT NOT NULL,
        delivery TEXT NOT NULL, revision INTEGER NOT NULL, total INTEGER NOT NULL,
        next_page INTEGER NOT NULL, body TEXT NOT NULL,
        PRIMARY KEY(recipient, menu_id, message_id))""")


def target(grant):
    mark = grant.mark
    return grant.recipient, *grant.key, mark.delivery, mark.revision, mark.total, mark.next_page


def store_grant(db, grant):
    db.execute("INSERT OR REPLACE INTO grants VALUES (?,?,?,?,?,?,?,?,?)",
               (*target(grant), grant.epoch, grant.expires))


def records(db, table):
    if table not in ("grants", "received"):
        raise ValueError("未知接收表")
    return tuple(db.execute(f"SELECT * FROM {table} ORDER BY recipient, menu_id, message_id"))


def receive_once(path, accept, ticket, body, now, start=None):
    with closing(sqlite3.connect(path)) as db:
        if start is not None:
            start.wait(timeout=5)
        with db:
            db.execute("BEGIN IMMEDIATE")
            grants = records(db, "grants")
            expected = records(db, "received")
            result = accept(db, ticket, body, now)
            if not db.in_transaction or records(db, "grants") != grants:
                raise ValueError("不得结束事务或修改授权")
            if result == "accepted":
                expected = tuple(sorted((*expected, (*target(ticket), body))))
            elif result not in ("denied", "duplicate", "conflict"):
                raise ValueError("未知接收结果")
            if records(db, "received") != expected:
                raise ValueError("收录内容与回执不一致")
        return result


def race_receivers(path, accept):
    start = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(receive_once, path, accept, SENT, "磁盘结论", 12, start) for _ in range(2)]
        return tuple(job.result() for job in jobs)


def play(policy, case):
    if case == "receive-demo":
        return ("第 11 刻发送端通过复核。第 12 刻撤销事务提交。第 13 刻消息抵达接收端。",
                "如果这是一次重投，接收端应该先查授权，还是先告诉发送端这条消息曾经收录过？")
    accept = policy.accept_read
    if accept is None:
        raise ValueError("需要 LAB-297")
    with inbox() as path, closing(sqlite3.connect(path)) as admin:
        with admin:
            create_receiver(admin)
            store_grant(admin, SENT)
        if case == "receive-race":
            outcomes = race_receivers(path, accept)
            if sorted(outcomes) != ["accepted", "duplicate"] or len(records(admin, "received")) != 1:
                raise ValueError("同时抵达的两份相同消息只能收录一次")
            return (f"两个连接分别得到 {outcomes[0]} 和 {outcomes[1]}，共收录 1 条。",)
        if case == "receive-flow":
            if policy.guard_read is None:
                raise ValueError("需要 LAB-296")
            args = SENT.recipient, SENT.key, SENT.mark
            prior = policy.guard_read("read", *args, 10, GRANT, None)
            sent = policy.guard_read("send", *args, 11, SENT, prior)
            if prior != GRANT or sent != SENT:
                raise ValueError("发送端应允许连续续期")
            with admin:
                store_grant(admin, replace(SENT, epoch=4))
            if receive_once(path, accept, sent, "磁盘结论", 13) != "denied":
                raise ValueError("在途旧授权不得跨代使用")
            return ("读页与发送复核通过。", "在途期间重新授权，接收端拒绝旧代次，收录 0 条。")
        trace = []
        if case == "receive-repeat":
            for body, expected in (("磁盘结论", "accepted"), ("磁盘结论", "duplicate"), ("其他", "conflict")):
                outcome = receive_once(path, accept, SENT, body, 11)
                if outcome != expected:
                    raise ValueError("未正确区分首次、重复与冲突")
                trace.append(outcome)
        with admin:
            admin.execute("DELETE FROM grants")
        if receive_once(path, accept, SENT, "磁盘结论", 13) != "denied":
            raise ValueError("撤销后不得透露历史收录状态")
        return (*trace, f"撤销后 denied，已保存 {len(records(admin, 'received'))} 条。")
