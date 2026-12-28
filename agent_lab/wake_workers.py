"""模拟多个后台执行者领取已经到期的续查任务。"""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import astuple, dataclass, replace
from threading import Barrier

from .evidence_journal import (PROBE_INTENT, Intent, PollResult, create_intents, create_wakeups,
                               defer_once, ledger, seed, wakeups)
from .page_inbox import inbox


@dataclass(frozen=True)
class WakeLease:
    ticket: Intent
    worker: str
    generation: int
    expires: int


def create_leases(db):
    db.execute("""CREATE TABLE wake_leases(
        run_id TEXT NOT NULL, token TEXT NOT NULL, worker TEXT NOT NULL,
        generation INTEGER NOT NULL, expires INTEGER NOT NULL,
        PRIMARY KEY(run_id, token))""")
    db.execute("""CREATE TRIGGER clear_lease AFTER DELETE ON intents
        BEGIN DELETE FROM wake_leases WHERE run_id=OLD.run_id AND token=OLD.token; END""")


def leases(db):
    return tuple(db.execute("SELECT * FROM wake_leases ORDER BY run_id, token"))


def take_once(path, take, worker, now, ttl, barrier=None):
    if barrier is not None:
        barrier.wait(timeout=5)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        before = ledger(db), wakeups(db)
        expected = leases(db)
        result = take(db, worker, now, ttl)
        if not db.in_transaction or (ledger(db), wakeups(db)) != before:
            raise ValueError("领取不得结束事务、结算或改写续查安排")
        if result is not None:
            if (not isinstance(result, WakeLease) or astuple(result.ticket) not in before[0][0]
                    or result.worker != worker or type(result.generation) is not int
                    or type(result.expires) is not int or result.expires != now + ttl):
                raise ValueError("返回租约与领取请求不符")
            key = result.ticket.run_id, result.ticket.token
            rest = [row for row in expected if row[:2] != key]
            expected = tuple(sorted([*rest, (*key, worker, result.generation, result.expires)]))
        if leases(db) != expected:
            raise ValueError("返回租约与持久化记录不一致")
        return result


CASES = {"trace-lease-demo": (), "trace-lease-race": (312,), "trace-lease-expire": (312,),
         "trace-lease-next": (312,), "trace-lease-flow": (311, 312)}


def play(policy, case):
    if case == "trace-lease-demo":
        return ("甲和乙同时看到一条到期续查。甲在第 32 刻先领取，租期 5 刻，随后失联。",
                "乙最早何时能接管？如果重启后的执行者也叫甲，如何区分两次领取？")
    take = policy.lease_wakeup
    if take is None:
        raise ValueError("需要 LAB-312")
    ticket = PROBE_INTENT
    other = replace(ticket, run_id="run-8", seq=1)
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            create_intents(db)
            create_wakeups(db)
            create_leases(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(ticket))
            db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
            if case == "trace-lease-next":
                db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(other))
                db.execute("INSERT INTO wakeups VALUES ('run-8','p-1',32)")
        if case == "trace-lease-race":
            barrier = Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(take_once, path, take, name, 32, 5, barrier) for name in ("甲", "乙")]
                winners = [lease for job in jobs if (lease := job.result()) is not None]
            if len(winners) != 1 or winners[0] != WakeLease(ticket, winners[0].worker, 1, 37):
                raise ValueError("同一到期任务只能被领取一次")
            return (f"{winners[0].worker} 获得第 1 代租约，另一位未领取。",)
        first = take_once(path, take, "甲", 32, 5)
        if first != WakeLease(ticket, "甲", 1, 37):
            raise ValueError("首次领取顺序或租期错误")
        if case == "trace-lease-next":
            if take_once(path, take, "乙", 32, 5) != WakeLease(other, "乙", 1, 37):
                raise ValueError("应跳过已被领取的任务")
            return ("甲领取 run-7，乙领取 run-8。相同调用编号属于不同运行。",)
        if take_once(path, take, "甲", 36, 5) is not None:
            raise ValueError("同名执行者不可提前重复领取")
        when = 37
        if case == "trace-lease-flow":
            if policy.defer_evidence is None:
                raise ValueError("需要 LAB-311")
            if defer_once(path, policy.defer_evidence, ticket, PollResult("limit", (34,), 40)) != "saved":
                raise ValueError("未保存新的等待期限")
            if take_once(path, take, "乙", 37, 5) is not None:
                raise ValueError("租约已过期，但最新续查时刻还未到")
            when = 40
        if take_once(path, take, "乙", when, 5) != WakeLease(ticket, "乙", 2, when + 5):
            raise ValueError("接管必须递增租约代次")
        return ("甲的租约在第 37 刻到期。", f"乙在第 {when} 刻取得第 2 代租约。")
