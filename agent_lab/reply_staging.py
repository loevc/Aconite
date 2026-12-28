"""暂存、冲突隔离与重连结算的 SQLite 练习场景。"""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import astuple, dataclass, replace
from threading import Barrier

from .evidence_journal import PROBE_INTENT, PROBE_RESULT, Intent, create_intents, create_wakeups, ledger, seed, wakeups
from .page_inbox import inbox
from .restart_fixture import create_staged
from .wake_workers import WakeLease, create_leases, create_receipts, guarded_commit, leases


def create_conflicts(db):
    db.execute("""CREATE TABLE reply_conflicts(
        run_id TEXT NOT NULL, seq INTEGER NOT NULL, token TEXT NOT NULL,
        tool TEXT NOT NULL, cost INTEGER NOT NULL, opened INTEGER NOT NULL,
        ended INTEGER NOT NULL, kind TEXT NOT NULL, PRIMARY KEY(run_id, seq))""")
    db.execute("""CREATE TRIGGER block_conflicted_settlement BEFORE INSERT ON settlements
        WHEN EXISTS(SELECT 1 FROM reply_conflicts WHERE run_id=NEW.run_id AND seq=NEW.seq)
        BEGIN SELECT RAISE(ABORT, 'unresolved reply conflict'); END""")


def evidence(db):
    return tuple(tuple(db.execute(f"SELECT * FROM {table} ORDER BY run_id, seq"))
                 for table in ("staged_replies", "reply_conflicts", "receipts"))


def staging_scene(policy, case):
    if case == "trace-stage-demo":
        return ("同一调用先收到 pass，再收到 pass，最后又收到 drop。",
                "如果只保留第一份结果，重启后的 Agent 怎样知道曾出现矛盾？")
    if policy.stage_reply is None:
        raise ValueError("需要 LAB-324")
    ticket = PROBE_INTENT
    first = PROBE_RESULT
    lease = WakeLease(ticket, "甲", 1, 42)
    mark = (*astuple(ticket), first.ended, first.kind)
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            for create in (create_intents, create_staged, create_receipts, create_conflicts, create_wakeups, create_leases):
                create(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(ticket))
            db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
            db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1','甲',1,42)")
            before = ledger(db), wakeups(db), leases(db)

        if case == "trace-stage-flow":
            if any(h is None for h in (policy.fence_wakeup, policy.settle_evidence, policy.reconcile_commit,
                                       policy.recover_reply, policy.promote_staged)):
                raise ValueError("需要 LAB-309、313、321–324")
            guarded_commit(path, policy.fence_wakeup, lease, 35,
                           lambda db, t: policy.stage_reply(db, t, first), "staged")
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
                if evidence(db) != ((mark,), (), ()) or (ledger(db), wakeups(db), leases(db)) != before:
                    raise ValueError("暂存不能提前结算或清理登记")
                status, reply = policy.recover_reply(db, ticket, policy.reconcile_commit)
                if status != "retry" or reply != first:
                    raise ValueError("重连后无法恢复原回执")
            guarded_commit(path, policy.fence_wakeup, lease, 36,
                           lambda db, t: policy.promote_staged(db, t, reply, policy.settle_evidence), "settled")
            with closing(sqlite3.connect(path)) as db:
                row = (ticket.run_id, ticket.seq, ticket.tool, 1, first.ended, "ok", first.kind)
                if (ledger(db) != ((), tuple(sorted((*before[0][1], row)))) or wakeups(db) or leases(db)
                        or evidence(db) != ((), (), (mark,))):
                    raise ValueError("最终结算或清理不完整")
            return ("第 35 刻暂存，重连后重建原回执，第 36 刻复核租约并结算一次",)

        barrier = Barrier(2)

        def save(reply, concurrent=True):
            with closing(sqlite3.connect(path)) as db, db:
                if concurrent:
                    barrier.wait(timeout=5)
                db.execute("BEGIN IMMEDIATE")
                result = policy.stage_reply(db, ticket, reply)
                if (not db.in_transaction or (ledger(db), wakeups(db), leases(db)) != before
                        or db.total_changes != int(result in ("staged", "conflict"))):
                    raise ValueError("暂存写入次数或事务边界不符")
                return result

        conflict = case == "trace-stage-conflict"
        other = replace(first, kind="drop") if conflict else first
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(save, reply) for reply in (first, other)]
            outcomes = [job.result() for job in jobs]
        if sorted(outcomes) != ["conflict" if conflict else "duplicate", "staged"]:
            raise ValueError("两个写入者必须区分首次写入、重复和冲突")
        winner = outcomes.index("staged")
        marks = (mark, (*mark[:-1], other.kind))
        if conflict and save((first, other)[winner], False) != "review":
            raise ValueError("冲突后即使原回执再次到达也要复核")
        with closing(sqlite3.connect(path)) as db:
            if evidence(db) != ((marks[winner],), (marks[1-winner],) if conflict else (), ()):
                raise ValueError("第一份回执和冲突证据必须分别保留")
        return ("矛盾回执分别保留，后续重放转复核" if conflict else "两次相同投递仅写入一次",)


@dataclass(frozen=True)
class Ruling:
    ticket: Intent
    first_ended: int
    first_kind: str
    rival_ended: int
    rival_kind: str
    reviewer: str
    choice: str
    reason: str

    def fields(self):
        return (*astuple(self.ticket), self.first_ended, self.first_kind, self.rival_ended,
                self.rival_kind, self.reviewer, self.choice, self.reason)


def create_rulings(db):
    db.execute("""CREATE TABLE reply_rulings(
        run_id TEXT NOT NULL, seq INTEGER NOT NULL, token TEXT NOT NULL,
        tool TEXT NOT NULL, cost INTEGER NOT NULL, opened INTEGER NOT NULL,
        first_ended INTEGER NOT NULL, first_kind TEXT NOT NULL,
        rival_ended INTEGER NOT NULL, rival_kind TEXT NOT NULL,
        reviewer TEXT NOT NULL, choice TEXT NOT NULL, reason TEXT NOT NULL,
        PRIMARY KEY(run_id, seq))""")
    db.execute("""CREATE TRIGGER deny_ruling_replace BEFORE INSERT ON reply_rulings
                  WHEN EXISTS(SELECT 1 FROM reply_rulings WHERE run_id=NEW.run_id AND seq=NEW.seq)
                  BEGIN SELECT RAISE(ABORT, 'immutable ruling'); END""")
    for action in ("UPDATE", "DELETE"):
        db.execute(f"""CREATE TRIGGER deny_ruling_{action} BEFORE {action} ON reply_rulings
                       BEGIN SELECT RAISE(ABORT, 'immutable ruling'); END""")


def ruling_scene(policy, case):
    if case == "trace-ruling-demo":
        return ("甲、乙同时查看 pass 与 drop，甲选择首份，乙选择冲突项。",
                "甲保存成功但页面超时。甲重试和乙提交时，系统如何区分重复与改判？")
    if policy.record_ruling is None:
        raise ValueError("需要 LAB-325")
    t = PROBE_INTENT
    first = Ruling(t, 26, "pass", 27, "drop", "甲", "first", "已核对原始探针记录")
    rival = replace(first, reviewer="乙", choice="rival", reason="已核对后续采样")
    race = case == "trace-ruling-race"
    stale = case == "trace-ruling-stale"
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            for create in (create_intents, create_staged, create_receipts, create_conflicts, create_rulings):
                create(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(t))
            if case == "trace-ruling-flow":
                if policy.stage_reply is None:
                    raise ValueError("需要 LAB-324")
                other = replace(PROBE_RESULT, ended=27, kind="drop")
                if (policy.stage_reply(db, t, PROBE_RESULT), policy.stage_reply(db, t, other)) != ("staged", "conflict"):
                    raise ValueError("必须先保存两份矛盾回执")
            else:
                db.execute("INSERT INTO staged_replies VALUES (?,?,?,?,?,?,?,?)", (*astuple(t), 26, "pass"))
                db.execute("INSERT INTO reply_conflicts VALUES (?,?,?,?,?,?,?,?)", (*astuple(t), 27, "drop"))
            if evidence(db) != (((*astuple(t), 26, "pass"),), ((*astuple(t), 27, "drop"),), ()):
                raise ValueError("证据快照不完整")
            if stale:
                db.execute("UPDATE reply_conflicts SET ended=28")
            before = ledger(db), evidence(db)

        def submit(request, barrier=None):
            with closing(sqlite3.connect(path)) as db, db:
                if barrier is not None:
                    barrier.wait(timeout=5)
                db.execute("BEGIN IMMEDIATE")
                result = policy.record_ruling(db, request)
                if (not db.in_transaction or db.total_changes != int(result == "recorded")
                        or (ledger(db), evidence(db)) != before):
                    raise ValueError("审核只能追加一次决定，不能改动证据或结束事务")
                return result

        if race:
            barrier = Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(submit, item, barrier) for item in (first, rival)]
                outcomes = [job.result() for job in jobs]
            if sorted(outcomes) != ["locked", "recorded"]:
                raise ValueError("同一冲突只能接受一个决定")
            winner = (first, rival)[outcomes.index("recorded")]
        else:
            winner = first
            if submit(first) != ("stale" if stale else "recorded"):
                raise ValueError("检查审核时看到的两份证据是否仍然有效")
        if not stale and submit(winner) != "duplicate":
            raise ValueError("相同请求重放不得产生第二份决定")
        with closing(sqlite3.connect(path)) as db:
            rows = tuple(db.execute("SELECT * FROM reply_rulings"))
            if rows != (() if stale else (winner.fields(),)):
                raise ValueError("审核记录必须完整保留原快照、审核人和理由")
            try:
                db.execute("INSERT INTO settlements VALUES ('run-7',2,'probe-log',1,26,'ok','pass')")
            except sqlite3.IntegrityError as exc:
                if str(exc) != "unresolved reply conflict":
                    raise
            else:
                raise ValueError("记录决定后仍须保留结算限制")
        if stale:
            return ("证据已变化，旧页面未写入决定",)
        return (f"{winner.reviewer} 的决定已记录，重放未重复写入", "两份证据仍在，结算继续受限")
