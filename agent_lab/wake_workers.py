"""模拟多个后台执行者领取已经到期的续查任务。"""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import astuple, dataclass, replace
from threading import Barrier

from .evidence_journal import (PROBE_INTENT, PROBE_RESULT, Intent, PollResult, create_intents, create_wakeups,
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


CASES.update({"trace-fence-demo": (), "trace-fence-expire": (313,), "trace-fence-generation": (313,),
              "trace-fence-delay": (313,), "trace-fence-flow": (309, 312, 313)})


def guarded_commit(path, fence, lease, now, write, expected):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        before = ledger(db), wakeups(db), leases(db)
        calls = []

        def apply(conn, ticket):
            if (expected == "fenced" or calls or conn is not db or not db.in_transaction
                    or ticket != lease.ticket or (ledger(db), wakeups(db), leases(db)) != before):
                raise ValueError("禁止越权、重复或跨事务写入")
            outcome = write(conn, ticket)
            calls.append((outcome, (ledger(db), wakeups(db), leases(db))))
            return outcome

        result = fence(db, lease, now, apply)
        if not db.in_transaction:
            raise ValueError("事务由调用方结束")
        after = ledger(db), wakeups(db), leases(db)
        if result != expected or (expected == "fenced" and (calls or after != before)):
            raise ValueError("失效租约必须拒绝写入并保留原状态")
        if expected != "fenced" and calls != [(expected, after)]:
            raise ValueError("有效租约须在同一事务中调用一次写入逻辑")
        return result


def fence_scene(policy, case):
    if case == "trace-fence-demo":
        return ("甲持第 1 代租约查询原调用。查询期间租约到期，同名新进程取得第 2 代租约。",
                "旧进程带着真实回执恢复。仅核对调用编号和执行者名字，能阻止旧进程写入吗？")
    fence = policy.fence_wakeup
    if fence is None:
        raise ValueError("需要 LAB-313")
    ticket = PROBE_INTENT
    flow = case == "trace-fence-flow"
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            create_intents(db)
            create_wakeups(db)
            create_leases(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(ticket))
            db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
            if not flow:
                db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1','甲',2,42)")
                if case == "trace-fence-delay":
                    db.execute("UPDATE wakeups SET resume_at=41")
        current = WakeLease(ticket, "甲", 2, 42)
        if not flow:
            presented, now = {
                "trace-fence-expire": (current, 42),
                "trace-fence-generation": (replace(current, generation=1), 38),
                "trace-fence-delay": (current, 40),
            }[case]
            guarded_commit(path, fence, presented, now, None, "fenced")
            return ("写入被拒绝，结算、登记、续查安排和租约均未改变。",)
        if policy.lease_wakeup is None or policy.settle_evidence is None:
            raise ValueError("需要 LAB-309 和 LAB-312")
        old = take_once(path, policy.lease_wakeup, "甲", 32, 5)
        fresh = take_once(path, policy.lease_wakeup, "甲", 37, 5)
        if old != replace(current, generation=1, expires=37) or fresh != current:
            raise ValueError("接管必须更换租约代次")

        def settle(db, intent):
            return policy.settle_evidence(db, intent, PROBE_RESULT)

        guarded_commit(path, fence, old, 38, settle, "fenced")
        guarded_commit(path, fence, fresh, 39, settle, "settled")
        guarded_commit(path, fence, fresh, 40, settle, "fenced")
        with closing(sqlite3.connect(path)) as db:
            active, rows = ledger(db)
            saved = tuple(row for row in rows if row[0] == ticket.run_id)
            if (active or wakeups(db) or leases(db) or len(saved) != 2
                    or saved[-1] != ("run-7", 2, ticket.tool, 1, 26, "ok", "pass")):
                raise ValueError("只允许现任执行者结算一次并清理关联记录")
        return ("第 1 代迟到回执被拒绝。", "第 2 代结算成功，释放登记。", "相同租约再次写入被拒绝。")


def play(policy, case):
    if case.startswith("trace-fence-"):
        return fence_scene(policy, case)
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
