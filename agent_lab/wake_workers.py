"""模拟多个后台执行者领取已经到期的续查任务。"""

import sqlite3
import subprocess
import sys
from collections import deque
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import closing
from dataclasses import astuple, dataclass, replace
from pathlib import Path
from queue import SimpleQueue
from threading import Barrier, BoundedSemaphore, Lock

from .evidence_journal import (PROBE_INTENT, PROBE_RESULT, CallResult, Intent, PollResult, create_intents, create_wakeups,
                               defer_once, ledger, seed, wakeups)
from .page_inbox import inbox
from .restart_fixture import CRASH, create_staged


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


CASES.update({"trace-renew-demo": (), "trace-renew-cap": (313, 314), "trace-renew-race": (313, 314),
              "trace-renew-takeover": (312, 313, 314), "trace-renew-flow": (309, 313, 314)})


def renew_once(path, policy, lease, now, ttl, ceiling, barrier=None):
    if barrier is not None:
        barrier.wait(timeout=5)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        before = ledger(db), wakeups(db)
        expected = leases(db)
        calls = []

        def fence(conn, presented, tick, apply):
            if conn is not db or presented != lease or tick != now or calls or leases(db) != expected:
                raise ValueError("续租必须在原事务写入前复核一次原租约")
            outcome = policy.fence_wakeup(conn, presented, tick, apply)
            calls.append((outcome, leases(conn)))
            return outcome

        result = policy.renew_wakeup(db, lease, now, ttl, ceiling, fence)
        if not db.in_transaction or (ledger(db), wakeups(db)) != before:
            raise ValueError("续租不得结算、更改续查时间或结束事务")
        status = "fenced"
        if result is not None:
            if (not isinstance(result, WakeLease) or type(result.expires) is not int
                    or result != replace(lease, expires=result.expires) or not lease.expires <= result.expires <= ceiling):
                raise ValueError("续租不能更换身份、缩短租期或超过上限")
            old = (lease.ticket.run_id, lease.ticket.token, lease.worker, lease.generation, lease.expires)
            if old not in expected:
                raise ValueError("不能续租过期快照")
            status = "renewed" if result.expires > lease.expires else "kept"
            expected = tuple((*row[:-1], result.expires) if row == old else row for row in expected)
        if calls != [(status, expected)] or leases(db) != expected:
            raise ValueError("续租结果、回调与持久化租约不一致")
        return result


def renew_scene(policy, case):
    if case == "trace-renew-demo":
        return ("第 35 刻收到心跳，租约原本到第 37 刻。请求再保留 8 刻，但任务最晚只能占用到第 41 刻。",
                "如果两条心跳都携带第 37 刻到期的快照，第二条能否接着第一条再延长一次？")
    if policy.renew_wakeup is None or policy.fence_wakeup is None:
        raise ValueError("需要 LAB-313 和 LAB-314")
    old = WakeLease(PROBE_INTENT, "甲", 1, 37)
    new = replace(old, expires=41)
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            create_intents(db)
            create_wakeups(db)
            create_leases(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(old.ticket))
            db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
            db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1','甲',1,37)")
        if case in ("trace-renew-race", "trace-renew-takeover"):
            takeover = case == "trace-renew-takeover"
            if takeover and policy.lease_wakeup is None:
                raise ValueError("需要 LAB-312")
            barrier = Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                a = pool.submit(renew_once, path, policy, old, 37 if takeover else 35, 8, 41, barrier)
                if takeover:
                    b = pool.submit(take_once, path, policy.lease_wakeup, "乙", 37, 5, barrier)
                else:
                    b = pool.submit(renew_once, path, policy, old, 35, 8, 41, barrier)
                pair = (a.result(), b.result())
            if takeover:
                if pair != (None, WakeLease(old.ticket, "乙", 2, 42)):
                    raise ValueError("到期边界只允许新执行者接管")
                return ("第 37 刻旧心跳失效，乙取得第 2 代租约。",)
            if pair not in ((None, new), (new, None)):
                raise ValueError("相同快照的并发续租只能成功一次")
            return ("一条心跳续到第 41 刻，另一条因快照过期被拒绝。",)
        fresh = renew_once(path, policy, old, 35, 8, 41)
        if fresh != new or renew_once(path, policy, fresh, 36, 2, 41) != new:
            raise ValueError("续租须遵守上限，短心跳不能缩短已有租期")
        if case == "trace-renew-cap":
            return ("第 1 代续到第 41 刻，短心跳未缩短租期。",)
        if policy.settle_evidence is None:
            raise ValueError("需要 LAB-309")

        def settle(db, ticket):
            return policy.settle_evidence(db, ticket, PROBE_RESULT)

        guarded_commit(path, policy.fence_wakeup, old, 36, settle, "fenced")
        guarded_commit(path, policy.fence_wakeup, fresh, 40, settle, "settled")
        with closing(sqlite3.connect(path)) as db:
            active, rows = ledger(db)
            if active or wakeups(db) or leases(db) or ("run-7", 2, old.ticket.tool, 1, 26, "ok", "pass") not in rows:
                raise ValueError("续租后的结算未完整提交")
        return ("第 36 刻旧快照已失效。", "第 40 刻用新快照结算成功。")


@dataclass(frozen=True)
class Arrival:
    at: int
    reply: CallResult


# 回执到达时刻、等待边界、心跳时刻、结算时持有的到期时刻、最终状态
WATCHES = {
    "trace-watch-tie": (35, (35,), (), 37, "settled"),
    "trace-watch-long": (40, (35, 38, 41), (35, 38), 41, "settled"),
    "trace-watch-expired": (41, (35, 38, 41), (35, 38), None, "expired"),
    "trace-watch-lost": (39, (35,), (35,), None, "fenced"),
    "trace-watch-flow": (38, (35, 38), (35,), 40, "settled"),
}
CASES["trace-watch-demo"] = ()
CASES.update({name: (309, 313, 314, 315) for name in WATCHES})


def watch_scene(policy, case):
    if case == "trace-watch-demo":
        return ("第 32 刻开始等回执，每 3 刻发一次心跳，租约初始到第 37 刻，最多续到第 41 刻。",
                "若回执和心跳同时到达，是先写入还是续租？如果此刻租约也到期呢？")
    if any(h is None for h in (policy.watch_wakeup, policy.fence_wakeup, policy.renew_wakeup, policy.settle_evidence)):
        raise ValueError("需要 LAB-309 和 LAB-313 至 LAB-315")
    arrival, limits, beats, commit_expiry, expected = WATCHES[case]
    initial = WakeLease(PROBE_INTENT, "甲", 1, 37)
    waits, renewals, commits, trace = [], [], [], []
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            create_intents(db)
            create_wakeups(db)
            create_leases(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(initial.ticket))
            db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
            db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1','甲',1,37)")

        def wait_until(boundary):
            if (type(boundary) is not int or len(waits) >= len(limits) or boundary != limits[len(waits)]
                    or len(waits) != len(renewals) or commits):
                raise ValueError("等待窗口越界或跳过心跳")
            waits.append(boundary)
            if case == "trace-watch-lost":
                with closing(sqlite3.connect(path)) as db, db:
                    db.execute("UPDATE wakeups SET resume_at=42")
            if arrival <= boundary:
                trace.append(f"第 {arrival} 刻收到回执")
                return Arrival(arrival, PROBE_RESULT)
            return None

        def renew(lease, now):
            if (type(now) is not int or len(renewals) >= len(beats) or now != beats[len(renewals)]
                    or len(waits) != len(renewals) + 1):
                raise ValueError("心跳时刻或顺序错误")
            renewals.append(now)
            fresh = renew_once(path, policy, lease, now, 5, 41)
            target = None if case == "trace-watch-lost" else replace(initial, expires={35: 40, 38: 41}[now])
            if fresh != target:
                raise ValueError("心跳后租约与预期不符")
            trace.append(f"第 {now} 刻心跳，" + (f"租约至 {fresh.expires}" if fresh else "续租被拒绝"))
            return fresh

        def commit(lease, now, reply):
            if (commits or commit_expiry is None or lease != replace(initial, expires=commit_expiry)
                    or type(now) is not int or now != arrival or reply != PROBE_RESULT or tuple(waits) != limits):
                raise ValueError("必须用最新有效快照在回执到达时结算一次")
            commits.append(now)
            return guarded_commit(path, policy.fence_wakeup, lease, now,
                                  lambda db, ticket: policy.settle_evidence(db, ticket, reply), "settled")

        result = policy.watch_wakeup(initial, 32, 3, wait_until, renew, commit)
        if (result != expected or tuple(waits) != limits or tuple(renewals) != beats
                or bool(commits) != (commit_expiry is not None)):
            raise ValueError("等待、续租与结算轨迹不一致")
        with closing(sqlite3.connect(path)) as db:
            active, rows = ledger(db)
            saved = tuple(r for r in rows if r[:2] == ("run-7", 2))
            if expected == "settled":
                if active or wakeups(db) or leases(db) or saved != (("run-7", 2, initial.ticket.tool, 1, 26, "ok", "pass"),):
                    raise ValueError("结算没有完整提交")
            elif active != (astuple(initial.ticket),) or saved:
                raise ValueError("失去租约时必须保留登记")
        return (*trace, f"本轮结束 {result}")


@dataclass(frozen=True)
class QueryHandle:
    future: Future[CallResult]
    wait_until: Callable[[int], Arrival | None]
    detach: Callable[[], None]


CASES["trace-scope-demo"] = ()
SCOPE_CASES = {
    "trace-scope-queued": ("fenced", ["open", "wait", "renew", "cancel", "detach"]),
    "trace-scope-running": ("fenced", ["open", "wait", "renew", "cancel", "detach"]),
    "trace-scope-expired": ("expired", ["open", "wait", "detach"]),
    "trace-scope-error": ("断线", ["open", "wait", "cancel", "detach"]),
    "trace-scope-flow": ("settled", ["open", "wait", "commit", "detach"]),
}
CASES.update({name: (315, 316) for name in SCOPE_CASES})


def scope_scene(policy, case):
    if case == "trace-scope-demo":
        queued, running = Future(), Future()
        running.set_running_or_notify_cancel()
        lines = (f"排队中 cancel() → {queued.cancel()}", f"执行中 cancel() → {running.cancel()}")
        running.set_result(PROBE_RESULT)
        return (*lines, "执行中的查询仍返回了回执。哪个本地资源必须在退出等待时释放？")
    if policy.scope_query is None or policy.watch_wakeup is None:
        raise ValueError("需要 LAB-315 和 LAB-316")
    expected, events = SCOPE_CASES[case]
    trace = []
    failure = OSError("断线")
    lease = WakeLease(PROBE_INTENT, "甲", 1, 35 if case == "trace-scope-expired" else 37)

    class Probe(Future):
        def cancel(self):
            trace.append("cancel")
            return super().cancel()

        def result(self, timeout=None):
            if not self.done():
                raise ValueError("不能阻塞等待迟到回执")
            return super().result(timeout)

    future = Probe()
    if case != "trace-scope-queued":
        future.set_running_or_notify_cancel()

    def wait(boundary):
        trace.append("wait")
        if boundary != 35 or trace != ["open", "wait"]:
            raise ValueError("只允许在订阅期间等待第一个窗口")
        if case == "trace-scope-error":
            raise failure
        if case in ("trace-scope-expired", "trace-scope-flow"):
            future.set_result(PROBE_RESULT)
            return Arrival(35, PROBE_RESULT)
        return None

    def start():
        trace.append("open")
        return QueryHandle(future, wait, lambda: trace.append("detach"))

    def renew(snapshot, now):
        trace.append("renew")
        if snapshot != lease or now != 35:
            raise ValueError("心跳参数错误")
        return None

    def commit(snapshot, now, reply):
        trace.append("commit")
        if (snapshot, now, reply) != (lease, 35, PROBE_RESULT):
            raise ValueError("结算参数错误")
        return "settled"

    def watch(wait_until):
        return policy.watch_wakeup(lease, 32, 3, wait_until, renew, commit)

    try:
        outcome = policy.scope_query(start, watch)
    except OSError as exc:
        if exc is not failure:
            raise
        outcome = str(exc)
    else:
        if case == "trace-scope-error":
            raise ValueError("断线异常被吞掉")
    if outcome != expected or trace != events or future.cancelled() != (case == "trace-scope-queued"):
        raise ValueError(f"检查退出结果和订阅释放顺序 {trace}")
    if future.running():
        future.set_result(PROBE_RESULT)
        if trace != events:
            raise ValueError("迟到回执触发了额外操作")
        return (" → ".join(trace), f"退出 {outcome}，取消失败，迟到回执未结算")
    return (" → ".join(trace), f"退出 {outcome}")


CASES.update({"trace-admit-demo": (), "trace-admit-race": (317,),
              "trace-admit-queued": (316, 317), "trace-admit-running": (316, 317)})


def admission_scene(policy, case):
    if case == "trace-admit-demo":
        job = Future()
        job.set_running_or_notify_cancel()
        lines = [f"第 35 刻订阅退出，取消成功 {job.cancel()}，查询仍在运行 {job.running()}"]
        job.add_done_callback(lambda _: lines.append("第 40 刻收到完成通知"))
        lines.append("第 36 刻另一条补查申请唯一的名额")
        job.set_result(PROBE_RESULT)
        return (*lines, "假如第 36 刻就放行，最多有几个查询同时在跑？")
    if policy.admit_query is None:
        raise ValueError("需要 LAB-317")
    limit = BoundedSemaphore(1)
    lock = Lock()
    attempts, launches, returns, detached = [], [], [], []

    def reserve():
        granted = limit.acquire(blocking=False)
        with lock:
            attempts.append(granted)
        return granted

    def release():
        with lock:
            returns.append(len(launches) == 1 and launches[0].future.done())
        limit.release()

    def launch():
        job = Future()
        if case != "trace-admit-queued":
            job.set_running_or_notify_cancel()
        handle = QueryHandle(job, lambda tick: None, lambda: detached.append(job))
        with lock:
            launches.append(handle)
        return handle

    def admit():
        return policy.admit_query(reserve, release, launch)

    if case == "trace-admit-race":
        barrier = Barrier(2)

        def compete():
            barrier.wait(timeout=5)
            return admit()

        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = [pool.submit(compete) for _ in range(2)]
            results = [task.result() for task in tasks]
        if (len(launches) != 1 or sum(r is None for r in results) != 1
                or not any(r is launches[0] for r in results) or sorted(attempts) != [False, True]
                or returns or detached or not launches[0].future.running()):
            raise ValueError("两个执行者竞争时只能启动一次")
        launches[0].future.set_exception(OSError("结果源关闭"))
        lines = ["两个执行者竞争一个名额，只有一个启动，随后查询异常结束"]
    else:
        if policy.scope_query is None:
            raise ValueError("需要 LAB-316")

        def start():
            handle = admit()
            if handle is None:
                raise ValueError("首次申请应取得空闲名额")
            return handle

        outcome = policy.scope_query(start, lambda wait: "fenced")
        if (outcome != "fenced" or len(launches) != 1 or attempts != [True]
                or detached != [launches[0].future]):
            raise ValueError("退出等待时应释放一次订阅")
        job = launches[0].future
        if case == "trace-admit-running":
            if not job.running() or returns or admit() is not None or attempts != [True, False] or len(launches) != 1:
                raise ValueError("取消失败时不得提前归还名额")
            job.set_result(PROBE_RESULT)
            lines = ["订阅已释放，第二次申请被拒，迟到回执抵达"]
        else:
            if not job.cancelled():
                raise ValueError("排队中的查询应被取消")
            lines = ["排队中的查询已取消，订阅已释放"]

    if returns != [True] or not limit.acquire(blocking=False):
        raise ValueError("查询终止时必须归还一次名额")
    limit.release()
    return (*lines, "唯一的名额已可复用")


CASES.update({"trace-dispatch-demo": (), "trace-dispatch-budget": (318,),
              "trace-dispatch-resume": (317, 318), "trace-dispatch-expire": (317, 318)})


def dispatch_scene(policy, case):
    if case == "trace-dispatch-demo":
        return ("第 32 刻，A 占用了唯一名额，B 和 C 仍在排队。B 在第 35 刻到期。",
                "如果 A 在第 34 刻完成，下一条该启动谁？换成第 35 刻呢？")
    dispatch = policy.dispatch_queries
    if dispatch is None:
        raise ValueError("需要 LAB-318")
    a, b, c = (WakeLease(replace(PROBE_INTENT, token=t), "甲", 1, expiry)
               for t, expiry in zip("ABC", (34, 35, 40)))
    ready, active = deque([a, b, c]), {}
    if case == "trace-dispatch-budget":
        def forbidden(lease):
            raise ValueError("本轮预算只够检查过期项")

        status = dispatch(ready, active, 35, 2, forbidden)
        if status != "yield" or list(ready) != [c] or active:
            raise ValueError("过期项也应消耗检查预算")
        return ("第 35 刻，检查两项后让出执行权，C 留在队首",)
    if policy.admit_query is None:
        raise ValueError("需要 LAB-317")
    limit = BoundedSemaphore(1)
    attempts, launched = [], {}

    def admit(lease):
        attempts.append(lease)
        if len(attempts) > 4:
            raise ValueError("名额不足时不能原地重试")

        def launch():
            handle = QueryHandle(Future(), lambda tick: None, lambda: None)
            handle.future.set_running_or_notify_cancel()
            launched[lease] = handle
            return handle

        return policy.admit_query(lambda: limit.acquire(blocking=False), limit.release, launch)

    def verify(now, expected, remaining, calls, started):
        status = dispatch(ready, active, now, 3, admit)
        if (status != expected or list(ready) != remaining or attempts != calls
                or list(launched) != started or active != launched
                or any(active[key] is not launched[key] for key in started)):
            raise ValueError(f"第 {now} 刻的队首、尝试顺序或已启动句柄不符")

    verify(32, "busy", [b, c], [a, b], [a])
    active[a].future.set_result(PROBE_RESULT)
    lines = ["第 32 刻启动 A，B 遭拒后保留 B、C"]
    if case == "trace-dispatch-expire":
        verify(35, "empty", [], [a, b, c], [a, c])
        lines.append("第 35 刻 B 已到期，直接启动 C")
    else:
        verify(34, "busy", [c], [a, b, b, c], [a, b])
        lines.append("第 34 刻从 B 继续，C 等待下一轮")
    for handle in active.values():
        if handle.future.running():
            handle.future.set_result(PROBE_RESULT)
    if not limit.acquire(blocking=False):
        raise ValueError("查询完成后名额未恢复")
    limit.release()
    return tuple(lines)


@dataclass(frozen=True)
class Completion:
    lease: WakeLease
    handle: QueryHandle


class CompletionInbox(SimpleQueue[Completion]):
    def get(self, block=True, timeout=None):
        if block:
            raise ValueError("不能阻塞调度线程")
        return super().get(False)


def notify_on_done(mailbox: SimpleQueue[Completion], lease: WakeLease, handle: QueryHandle):
    """后台回调只投递通知，active 由调度线程独占。"""
    handle.future.add_done_callback(lambda _: mailbox.put(Completion(lease, handle)))


CASES.update({"trace-collect-demo": (), "trace-collect-stale": (319,),
              "trace-collect-budget": (319,), "trace-collect-flow": (318, 319)})


def collection_scene(policy, case):
    mailbox = CompletionInbox()
    a, b = (WakeLease(replace(PROBE_INTENT, token=t), "甲", 1, 40) for t in "AB")

    def forbidden(*args):
        raise ValueError("交接前不能等待或释放订阅")

    def launch(lease):
        handle = QueryHandle(Future(), forbidden, forbidden)
        notify_on_done(mailbox, lease, handle)
        return handle

    active = {}
    if case == "trace-collect-flow":
        if policy.dispatch_queries is None:
            raise ValueError("需要 LAB-318")
        ready = deque([a, b])
        if policy.dispatch_queries(ready, active, 32, 2, launch) != "empty" or ready or list(active) != [a, b]:
            raise ValueError("必须先按 A、B 顺序启动两条补查")
    else:
        active.update({a: launch(a), b: launch(b)})
    first, second = active[a], active[b]
    if case == "trace-collect-demo":
        second.future.set_result(PROBE_RESULT)
        first.future.cancel()
        order = "、".join(mailbox.get_nowait().lease.ticket.token for _ in range(2))
        return ("启动顺序 A、B。B 成功，A 取消。", f"通知顺序 {order}。交接前仍登记了 {len(active)} 个句柄。")
    if policy.collect_queries is None:
        raise ValueError("需要 LAB-319")

    def verify(budget, expected, remaining):
        batch = policy.collect_queries(active, mailbox, budget)
        if (batch != expected or any(x.handle is not y.handle for x, y in zip(batch, expected))
                or active.keys() != remaining.keys() or any(active[k] is not h for k, h in remaining.items())):
            raise ValueError("核对交接顺序、原句柄身份和剩余登记")

    if case == "trace-collect-stale":
        fresh = launch(a)
        active[a] = fresh
        first.future.set_result(PROBE_RESULT)
        verify(1, (), {a: fresh, b: second})
        fresh.future.set_exception(OSError("断线"))
        second.future.cancel()
        verify(2, (Completion(a, fresh), Completion(b, second)), {})
        lines = ("旧回执没有移除替换后的句柄", "异常与取消均已交接")
    elif case == "trace-collect-budget":
        second.future.cancel()
        mailbox.put(Completion(b, second))
        first.future.set_result(PROBE_RESULT)
        verify(2, (Completion(b, second),), {a: first})
        if mailbox.qsize() != 1:
            raise ValueError("重复通知也要占一次预算")
        verify(2, (Completion(a, first),), {})
        lines = ("首轮处理 B 和重复通知，次轮交接 A",)
    else:
        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(second.future.set_result, PROBE_RESULT).result()
            pool.submit(first.future.set_result, PROBE_RESULT).result()
        verify(3, (Completion(b, second), Completion(a, first)), {})
        lines = ("后台线程先完成 B，调度线程按 B、A 顺序接管",)
    if not mailbox.empty():
        raise ValueError("仍有未消费的通知")
    return lines


CASES.update({"trace-finish-demo": (), "trace-finish-mixed": (320,),
              "trace-finish-flow": (309, 313, 319, 320), "trace-finish-rollback": (309, 313, 319, 320)})


CASES.update({"trace-ack-demo": (), "trace-ack-legacy": (321,),
              "trace-ack-lost": (309, 313, 319, 320, 321),
              "trace-ack-retry": (309, 313, 319, 320, 321)})


def create_receipts(db):
    db.execute("""CREATE TABLE receipts(
        run_id TEXT NOT NULL, seq INTEGER NOT NULL, token TEXT NOT NULL,
        tool TEXT NOT NULL, cost INTEGER NOT NULL, opened INTEGER NOT NULL,
        ended INTEGER NOT NULL, kind TEXT NOT NULL, PRIMARY KEY(run_id, seq))""")


def inspect_commit(path, policy, ticket, reply):
    if policy.reconcile_commit is None:
        raise ValueError("需要 LAB-321")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        result = policy.reconcile_commit(db, ticket, reply)
        if not db.in_transaction or db.total_changes:
            raise ValueError("只能读取调用方提供的事务快照")
        return result


def finish_scene(policy, case):
    if case == "trace-ack-demo":
        return ("甲在提交前断线，乙在提交后丢失确认。两边都收到同样的异常。",
                "旧结算表只记录运行、序号和结果等字段，没有调用 token。怎样证明是这次调用？")
    if case == "trace-ack-legacy":
        with inbox() as path:
            seed(path, case)
            with closing(sqlite3.connect(path)) as db, db:
                create_intents(db)
                create_receipts(db)
                db.execute("INSERT INTO settlements VALUES ('run-7',2,'probe-log',1,26,'ok','pass')")
            if inspect_commit(path, policy, PROBE_INTENT, PROBE_RESULT) != "review":
                raise ValueError("缺少调用凭据不能认定提交成功")
        return ("旧记录缺少调用凭据，转人工复核",)
    if case == "trace-finish-demo":
        cancelled, failed = Future(), Future()
        cancelled.cancel()
        failed.set_exception(OSError("读取失败"))
        return (f"甲已完成 {cancelled.done()}，已取消 {cancelled.cancelled()}",
                f"乙已完成 {failed.done()}，已取消 {failed.cancelled()}，读取失败",
                "丙成功拿到回执，但数据库写入失败。哪一项可以直接用原回执重试结算？")
    finish = policy.finish_queries
    if finish is None:
        raise ValueError("需要 LAB-320")
    lease = WakeLease(PROBE_INTENT, "甲", 1, 40)
    leases_in_order = [replace(lease, ticket=replace(PROBE_INTENT, token=t)) for t in ("x", "y")] + [lease]
    mailbox, active, detached, reports = CompletionInbox(), {}, [], []

    def forbidden(*args):
        raise ValueError("已完成的查询不能再次等待")

    for key in leases_in_order:
        job = Future()
        active[key] = QueryHandle(job, forbidden, lambda k=key: detached.append(k))
        notify_on_done(mailbox, key, active[key])
    x, y, z = leases_in_order
    active[x].future.cancel()
    active[y].future.set_exception(OSError("读取失败"))
    active[z].future.set_result(PROBE_RESULT)
    expected = [(x, "cancelled"), (y, "failed")]
    writes = []

    def verify_write(key, reply):
        if (key != lease or reply is not PROBE_RESULT or reports != expected or detached != [x, y]):
            raise ValueError("仅可提交成功回执，须先处理前两项")
        writes.append(key)

    if case == "trace-finish-mixed":
        pending = deque(mailbox.get_nowait() for _ in range(3))

        def reject(key, reply):
            verify_write(key, reply)
            return "fenced"

        finish(pending, reports, reject)
        if pending or reports != expected + [(z, "fenced")] or detached != leases_in_order or writes != [z]:
            raise ValueError("检查混合批次的状态和资源释放顺序")
        return ("取消、读取失败、失去写权限，各释放一次订阅",)

    if any(h is None for h in (policy.collect_queries, policy.fence_wakeup, policy.settle_evidence)):
        raise ValueError("需要 LAB-309、313、319、320")
    pending = deque(policy.collect_queries(active, mailbox, 3))
    if active or not mailbox.empty() or [item.lease for item in pending] != leases_in_order:
        raise ValueError("交接顺序不符")
    reconcile = case.startswith("trace-ack-")
    rollback = case in ("trace-finish-rollback", "trace-ack-retry")
    failure = sqlite3.OperationalError("未收到提交确认")
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            if reconcile:
                create_receipts(db)
            create_intents(db)
            create_wakeups(db)
            create_leases(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(PROBE_INTENT))
            db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
            db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1','甲',1,40)")
            before = ledger(db), wakeups(db), leases(db)

        def commit(key, reply):
            verify_write(key, reply)

            def write(db, ticket):
                result = policy.settle_evidence(db, ticket, reply)
                if reconcile and result == "settled":
                    db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)",
                               (*astuple(ticket), reply.ended, reply.kind))
                if rollback and len(writes) == 1:
                    raise failure
                return result

            result = guarded_commit(path, policy.fence_wakeup, key, 35 + len(writes), write, "settled")
            if case == "trace-ack-lost":
                raise failure
            return result

        if rollback or reconcile:
            last = pending[-1]
            try:
                finish(pending, reports, commit)
            except sqlite3.OperationalError as exc:
                if exc is not failure:
                    raise
            else:
                raise ValueError("不能吞掉事务异常")
            with closing(sqlite3.connect(path)) as db:
                if rollback and (ledger(db), wakeups(db), leases(db)) != before:
                    raise ValueError("事务中断后登记或结算已改变")
                if reconcile:
                    marks = tuple(db.execute("SELECT * FROM receipts"))
                    expected_marks = () if rollback else ((*astuple(lease.ticket), 26, "pass"),)
                    if marks != expected_marks:
                        raise ValueError("凭据必须与结算同时提交或回滚")
            if list(pending) != [last] or reports != expected or detached != [x, y]:
                raise ValueError("应保留未提交的队首和订阅")
        resume = commit
        if reconcile:
            decision = inspect_commit(path, policy, lease.ticket, PROBE_RESULT)
            if decision != ("retry" if rollback else "confirmed"):
                raise ValueError("重新连接后未正确识别提交结果")
            if decision == "confirmed":
                def resume(key, reply):
                    if key != lease or reply is not PROBE_RESULT:
                        raise ValueError("必须复用已确认的原回执")
                    return "settled"

        finish(pending, reports, resume)
        with closing(sqlite3.connect(path)) as db:
            remaining, rows = ledger(db)
            saved = tuple(r for r in rows if r[:2] == ("run-7", 2))
            if reconcile and tuple(db.execute("SELECT * FROM receipts")) != ((*astuple(lease.ticket), 26, "pass"),):
                raise ValueError("最终结算必须有对应的调用凭据")
            if remaining or wakeups(db) or leases(db) or saved != (("run-7", 2, lease.ticket.tool, 1, 26, "ok", "pass"),):
                raise ValueError("应持久化一次结算并清理登记")
        if (pending or reports != expected + [(z, "settled")] or detached != leases_in_order
                or writes != [z] * (2 if rollback else 1)):
            raise ValueError("批次报告或释放次数不符")
        if reconcile:
            return (f"新连接核对结果 {decision}", f"尝试写入 {len(writes)} 次，最终结算一次")
        return ("事务回滚后复用原回执" if rollback else "三条通知按序交接", "成功结算一次，释放三份订阅")


RESTARTS = {
    "trace-restart-missing": ("before-stage", "lookup", (1, 0, 0)),
    "trace-restart-staged": ("during-commit", "retry", (1, 1, 0)),
    "trace-restart-saved": ("after-commit", "confirmed", (0, 0, 1)),
}
CASES.update({"trace-restart-demo": (), "trace-restart-missing": (322,),
              "trace-restart-staged": (321, 322), "trace-restart-saved": (321, 322)})


def run_interrupted_writer(path, point):
    proc = subprocess.run([sys.executable, "-m", "agent_lab.restart_fixture", str(path), point],
                          cwd=Path(__file__).resolve().parents[1], timeout=15, check=False)
    if proc.returncode != CRASH:
        raise RuntimeError(f"练习子进程未到达断点 {point}，退出码 {proc.returncode}")


def restart_scene(policy, case):
    demo = case == "trace-restart-demo"
    if not demo and policy.recover_reply is None:
        raise ValueError("需要 LAB-322")
    lines = []
    for point, expected, counts in (RESTARTS.values() if demo else [RESTARTS[case]]):
        with inbox() as path:
            seed(path, case)
            with closing(sqlite3.connect(path)) as db, db:
                create_intents(db)
                create_receipts(db)
                create_staged(db)
                db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(PROBE_INTENT))
            run_interrupted_writer(path, point)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
                actual = tuple(db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                               for table in ("intents", "staged_replies", "receipts"))
                rows = db.execute("SELECT COUNT(*) FROM settlements WHERE run_id='run-7' AND seq=2").fetchone()
                if actual != counts or rows != (counts[2],):
                    raise ValueError("重启后的磁盘状态不符")
                lines.append(f"{point}  登记 {actual[0]}，暂存 {actual[1]}，凭据 {actual[2]}")
                if demo:
                    continue
                calls = []

                def reconcile(conn, ticket, reply):
                    if conn is not db or ticket != PROBE_INTENT or reply != PROBE_RESULT or calls:
                        raise ValueError("必须在同一快照中核对一次重建的回执")
                    if policy.reconcile_commit is None:
                        raise ValueError("需要 LAB-321")
                    calls.append(reply)
                    return policy.reconcile_commit(conn, ticket, reply)

                outcome = policy.recover_reply(db, PROBE_INTENT, reconcile)
                saved = PROBE_RESULT if expected == "retry" else None
                if (outcome != (expected, saved) or len(calls) != int(expected != "lookup")
                        or not db.in_transaction or db.total_changes):
                    raise ValueError("检查恢复状态、返回的回执和事务边界")
                lines.append(f"重启决策 {expected}")
    return tuple(lines)


CASES.update({"trace-promote-demo": (), "trace-promote-changed": (323,),
              "trace-promote-rollback": (309, 323), "trace-promote-race": (309, 313, 321, 322, 323)})


def promotion_scene(policy, case):
    if case == "trace-promote-demo":
        return ("两个恢复线程都读到同一份暂存回执，均得到 retry。第一条写事务提交后，登记已清除。",
                "第二个线程拿到写锁时，哪些只读阶段的判断已经过期？")
    if policy.promote_staged is None:
        raise ValueError("需要 LAB-323")
    race = case == "trace-promote-race"
    changed = case == "trace-promote-changed"
    if not changed and policy.settle_evidence is None:
        raise ValueError("需要 LAB-309")
    if race and any(h is None for h in (policy.fence_wakeup, policy.recover_reply, policy.reconcile_commit)):
        raise ValueError("需要 LAB-313、321、322")
    lease = WakeLease(PROBE_INTENT, "甲", 2, 42)
    mark = (*astuple(PROBE_INTENT), PROBE_RESULT.ended, PROBE_RESULT.kind)

    def snapshot(db):
        return (ledger(db), wakeups(db), leases(db), tuple(db.execute("SELECT * FROM staged_replies")),
                tuple(db.execute("SELECT * FROM receipts")))

    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            for create in (create_intents, create_receipts, create_staged, create_wakeups, create_leases):
                create(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(PROBE_INTENT))
            db.execute("INSERT INTO wakeups VALUES ('run-7','p-1',32)")
            db.execute("INSERT INTO wake_leases VALUES ('run-7','p-1','甲',2,42)")
        run_interrupted_writer(path, "during-commit")
        with closing(sqlite3.connect(path)) as db, db:
            if changed:
                db.execute("UPDATE staged_replies SET kind='drop'")
            elif not race:
                db.execute("""CREATE TRIGGER fail_promotion BEFORE DELETE ON staged_replies
                              WHEN EXISTS(SELECT 1 FROM receipts WHERE run_id=OLD.run_id AND seq=OLD.seq)
                              AND EXISTS(SELECT 1 FROM settlements WHERE run_id=OLD.run_id AND seq=OLD.seq)
                              BEGIN SELECT RAISE(ABORT,'staging fault'); END""")
            before = snapshot(db)
        barrier = Barrier(2)

        def attempt():
            reply = PROBE_RESULT
            if race:
                with closing(sqlite3.connect(path)) as db, db:
                    db.execute("PRAGMA query_only=ON")
                    db.execute("BEGIN")
                    status, reply = policy.recover_reply(db, lease.ticket, policy.reconcile_commit)
                    if status != "retry" or reply != PROBE_RESULT:
                        raise ValueError("两名恢复者都应先读到同一份暂存")
                barrier.wait(timeout=5)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                calls = []

                def settle(conn, ticket, result):
                    if changed or calls or conn is not db or ticket != lease.ticket or result != reply:
                        raise ValueError("结算只能使用原事务和已核对的回执一次")
                    if snapshot(db) != before or not db.in_transaction:
                        raise ValueError("结算前不能修改数据")
                    calls.append(ticket)
                    return policy.settle_evidence(conn, ticket, result)

                def apply(conn, ticket):
                    return policy.promote_staged(conn, ticket, reply, settle)

                outcome = (policy.fence_wakeup(db, lease, 38, apply) if race else apply(db, lease.ticket))
                if not db.in_transaction or len(calls) != int(outcome == "settled"):
                    raise ValueError("检查结算次数与事务边界")
                return outcome

        if race:
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(attempt) for _ in range(2)]
                if sorted(job.result() for job in jobs) != ["fenced", "settled"]:
                    raise ValueError("只允许一名恢复者结算")
            with closing(sqlite3.connect(path)) as db:
                row = ("run-7", 2, lease.ticket.tool, 1, 26, "ok", "pass")
                rows = tuple(sorted((*before[0][1], row)))
                if snapshot(db) != (((), rows), (), (), (), (mark,)):
                    raise ValueError("最终凭据、结算或关联清理不完整")
            return ("两名恢复者均读到 retry，仅一次结算成功，另一次写入被拒绝",)
        if changed:
            if attempt() != "review":
                raise ValueError("暂存内容已变化，需复核")
        else:
            try:
                attempt()
            except sqlite3.IntegrityError as exc:
                if str(exc) != "staging fault":
                    raise
            else:
                raise ValueError("删除暂存时的异常必须传播")
        with closing(sqlite3.connect(path)) as db:
            if snapshot(db) != before:
                raise ValueError("失败时须完整保留原始状态")
        return ("暂存变化，保留现场" if changed else "清理失败，结算与凭据均已回滚",)


CASES.update({"trace-stage-demo": (), "trace-stage-repeat": (324,), "trace-stage-conflict": (324,),
              "trace-stage-flow": (309, 313, 321, 322, 323, 324)})


CASES.update({"trace-ruling-demo": (), "trace-ruling-stale": (325,),
              "trace-ruling-race": (325,), "trace-ruling-flow": (324, 325)})


CASES.update({"trace-verdict-demo": (), "trace-verdict-stale": (326,), "trace-verdict-rollback": (326,),
              "trace-verdict-flow": (309, 313, 323, 325, 326)})


CASES.update({"trace-project-demo": (), "trace-project-pending": (327,), "trace-project-drift": (327,),
              "trace-project-pass": (300, 327), "trace-project-drop": (300, 327)})


CASES.update({"trace-remap-demo": (), "trace-remap-gaps": (328,), "trace-remap-invalid": (328,),
              "trace-remap-flow": (300, 327, 328), "trace-remap-conflict": (300, 327, 328)})


CASES.update({"trace-refresh-demo": (), "trace-refresh-revoke": (329,), "trace-refresh-churn": (329,),
              "trace-refresh-flow": (300, 328, 329)})


CASES.update({"trace-display-demo": (), "trace-display-revoke": (330,), "trace-display-invalid": (330,),
              "trace-display-drift": (330,), "trace-display-flow": (300, 328, 329, 330)})


CASES.update({"trace-audience-demo": (), "trace-audience-split": (331,),
              "trace-audience-regrant": (331,), "trace-audience-flow": (300, 328, 331)})


CASES.update({"trace-fill-demo": (), "trace-fill-race": (332,), "trace-fill-regrant": (332,),
              "trace-fill-rollback": (332,), "trace-fill-flow": (331, 332)})


CASES.update({"trace-leader-demo": (), "trace-leader-race": (333,), "trace-leader-split": (333,),
              "trace-leader-expiry": (333,), "trace-leader-flow": (332, 333)})


CASES.update({"trace-seal-demo": (), "trace-seal-stale": (334,), "trace-seal-replay": (334,),
              "trace-seal-race": (332, 333, 334), "trace-seal-rollback": (332, 334)})


CASES.update({"trace-serve-demo": (), "trace-serve-wait": (335,), "trace-serve-conflict": (335,),
              "trace-serve-revoke": (331, 332, 333, 334, 335), "trace-serve-flow": (331, 332, 333, 334, 335)})


CASES.update({"trace-notify-demo": (), "trace-notify-gap": (336,), "trace-notify-noise": (336,),
              "trace-notify-revoke": (335, 336), "trace-notify-flow": (335, 336)})


CASES.update({"trace-signal-demo": (), "trace-signal-rollback": (337,), "trace-signal-other": (337,),
              "trace-signal-flow": (331, 336, 337), "trace-signal-revoke": (336, 337)})


CASES.update({"trace-fanout-demo": (), "trace-fanout-tabs": (338,), "trace-fanout-regrant": (338,),
              "trace-fanout-reset": (338,), "trace-fanout-flow": (331, 338)})


CASES.update({"trace-rotate-demo": (), "trace-rotate-wrap": (339,),
              "trace-rotate-fair": (339,), "trace-rotate-flow": (338, 339)})


CASES.update({"trace-rebase-demo": (), "trace-rebase-reorder": (340,),
              "trace-rebase-reopen": (340,), "trace-rebase-flow": (339, 340)})


CASES.update({"trace-sweep-demo": (), "trace-sweep-churn": (341,),
              "trace-sweep-fair": (341,), "trace-sweep-flow": (339, 340, 341)})


CASES.update({"trace-step-demo": (), "trace-step-timeout": (342,),
              "trace-step-quiet": (342,), "trace-step-flow": (341, 342)})


CASES.update({"trace-redeliver-demo": (), "trace-redeliver-partial": (343,),
              "trace-redeliver-reopen": (343,), "trace-redeliver-flow": (342, 343)})


CASES.update({"trace-receipt-demo": (), "trace-receipt-before": (344,),
              "trace-receipt-after": (344,), "trace-receipt-flow": (343, 344)})


CASES.update({"trace-effect-demo": (), "trace-effect-crash": (345,),
              "trace-effect-race": (345,), "trace-effect-flow": (344, 345)})


CASES.update({"trace-backoff-demo": (), "trace-backoff-fair": (346,),
              "trace-backoff-park": (346,), "trace-backoff-flow": (345, 346)})


CASES.update({"trace-restore-demo": (), "trace-restore-order": (347,),
              "trace-restore-corrupt": (347,), "trace-restore-flow": (346, 347)})


CASES.update({"trace-save-demo": (), "trace-save-merge": (348,),
              "trace-save-rollback": (348,), "trace-save-flow": (346, 347, 348)})


CASES.update({"trace-cas-demo": (), "trace-cas-stale": (349,),
              "trace-cas-rollback": (349,), "trace-cas-flow": (348, 349)})


CASES.update({"trace-cycle-demo": (), "trace-cycle-refresh": (350,),
              "trace-cycle-busy": (350,), "trace-cycle-flow": (345, 346, 347, 348, 349, 350)})


CASES.update({"trace-prefix-demo": (), "trace-prefix-edit": (351,),
              "trace-prefix-scope": (351,), "trace-prefix-expiry": (351,)})


CASES.update({"trace-prefill-demo": (), "trace-prefill-window": (352,),
              "trace-prefill-points": (352,), "trace-prefill-flow": (351, 352)})


CASES.update({"trace-pin-demo": (), "trace-pin-evict": (353,), "trace-pin-revoke": (353,),
              "trace-pin-error": (353,), "trace-pin-flow": (351, 352, 353)})


CASES.update({"trace-drain-demo": (), "trace-drain-stop": (354,), "trace-drain-limit": (354,),
              "trace-drain-error": (354,), "trace-drain-flow": (353, 354)})


CASES.update({"trace-meter-demo": (), "trace-meter-cancel": (355,),
              "trace-meter-late": (355,), "trace-meter-flow": (354, 355)})


CASES.update({"trace-ledger-delta-demo": (), "trace-ledger-delta-replay": (356,),
              "trace-ledger-delta-conflict": (356,), "trace-ledger-delta-flow": (355, 356)})


CASES.update({"trace-post-demo": (), "trace-post-replay": (357,),
              "trace-post-rollback": (357,), "trace-post-flow": (356, 357)})


CASES.update({"trace-balance-demo": (), "trace-balance-offset": (358,),
              "trace-balance-orphan": (358,), "trace-balance-flow": (357, 358)})


CASES.update({"trace-disclose-demo": (), "trace-disclose-group": (359,),
              "trace-disclose-hidden": (359,), "trace-disclose-flow": (358, 359)})


CASES.update({"trace-share-check-demo": (), "trace-share-check-join": (360,),
              "trace-share-check-revoke": (360,), "trace-share-check-busy": (360,),
              "trace-share-check-flow": (358, 359, 360)})


CASES.update({"trace-ackcheck-demo": (), "trace-ackcheck-gap": (361,),
              "trace-ackcheck-conflict": (361,), "trace-ackcheck-flow": (360, 361)})


CASES.update({"trace-ackpage-demo": (), "trace-ackpage-gap": (362,),
              "trace-ackpage-overlap": (362,), "trace-ackpage-flow": (361, 362)})


CASES.update({"trace-ackgap-demo": (), "trace-ackgap-budget": (363,),
              "trace-ackgap-expire": (363,), "trace-ackgap-flow": (361, 362, 363)})


CASES.update({"trace-acklease-demo": (), "trace-acklease-late": (364,),
              "trace-acklease-conflict": (364,), "trace-acklease-flow": (363, 364)})
CASES.update({"trace-acktimer-demo": (), "trace-acktimer-overlap": (365,),
              "trace-acktimer-flow": (363, 364, 365)})
CASES.update({"trace-ackcap-demo": (), "trace-ackcap-empty": (366,),
              "trace-ackcap-flow": (363, 364, 365, 366)})
CASES.update({"trace-ackrace-demo": (), "trace-ackrace-lost": (367,),
              "trace-ackrace-flow": (366, 367)})
CASES.update({"trace-ackwrite-demo": (), "trace-ackwrite-fence": (368,),
              "trace-ackwrite-flow": (367, 368)})
CASES.update({"trace-ackdispatch-demo": (), "trace-ackdispatch-late": (369,),
              "trace-ackdispatch-flow": (364, 368, 369)})
CASES.update({"trace-ackrun-demo": (), "trace-ackrun-timeout": (370,),
              "trace-ackrun-flow": tuple(range(361, 371))})


def play(policy, case):
    if case.startswith("trace-ackrun-"):
        from .receipt_run import receipt_run_scene
        return receipt_run_scene(policy, case)
    if case.startswith("trace-ackdispatch-"):
        from .receipt_store import dispatch_scene as receipt_dispatch_scene
        return receipt_dispatch_scene(policy, case)
    if case.startswith("trace-ackwrite-"):
        from .receipt_store import write_scene
        return write_scene(policy, case)
    if case.startswith("trace-ackrace-"):
        from .receipt_store import race_scene
        return race_scene(policy, case)
    if case.startswith("trace-ackcap-"):
        from .report_receipts import cap_scene
        return cap_scene(policy, case)
    if case.startswith("trace-acktimer-"):
        from .report_receipts import timer_scene
        return timer_scene(policy, case)
    if case.startswith("trace-acklease-"):
        from .report_receipts import lease_scene
        return lease_scene(policy, case)
    if case.startswith("trace-ackgap-"):
        from .report_receipts import gap_scene
        return gap_scene(policy, case)
    if case.startswith("trace-ackpage-"):
        from .report_receipts import page_scene
        return page_scene(policy, case)
    if case.startswith("trace-ackcheck-"):
        from .report_receipts import receipt_scene
        return receipt_scene(policy, case)
    if case.startswith("trace-share-check-"):
        from .usage_report import delivery_scene
        return delivery_scene(policy, case)
    if case.startswith("trace-disclose-"):
        from .usage_report import disclose_scene
        return disclose_scene(policy, case)
    if case.startswith("trace-balance-"):
        from .usage_ledger import balance_scene
        return balance_scene(policy, case)
    if case.startswith("trace-post-"):
        from .usage_ledger import post_scene
        return post_scene(policy, case)
    if case.startswith("trace-ledger-delta-"):
        from .token_stream import delta_scene
        return delta_scene(policy, case)
    if case.startswith("trace-meter-"):
        from .token_stream import meter_scene
        return meter_scene(policy, case)
    if case.startswith("trace-drain-"):
        from .token_stream import drain_scene
        return drain_scene(policy, case)
    if case.startswith("trace-pin-"):
        from .prompt_cache import pin_scene
        return pin_scene(policy, case)
    if case.startswith("trace-prefill-"):
        from .prompt_cache import prefill_scene
        return prefill_scene(policy, case)
    if case.startswith("trace-prefix-"):
        from .prompt_cache import prefix_scene
        return prefix_scene(policy, case)
    if case.startswith("trace-cycle-"):
        from .schedule_cycle import cycle_scene
        return cycle_scene(policy, case)
    if case.startswith("trace-cas-"):
        from .schedule_version import cas_scene
        return cas_scene(policy, case)
    if case.startswith("trace-save-"):
        from .notice_schedule import save_scene
        return save_scene(policy, case)
    if case.startswith("trace-restore-"):
        from .notice_schedule import restore_scene
        return restore_scene(policy, case)
    if case.startswith("trace-backoff-"):
        from .notice_schedule import backoff_scene
        return backoff_scene(policy, case)
    if case.startswith("trace-effect-"):
        from .notice_effects import effect_scene
        return effect_scene(policy, case)
    if case.startswith("trace-receipt-"):
        from .notice_inbox import receipt_scene
        return receipt_scene(policy, case)
    if case.startswith("trace-redeliver-"):
        from .subscription_queue import redeliver_scene
        return redeliver_scene(policy, case)
    if case.startswith("trace-step-"):
        from .subscription_queue import step_scene
        return step_scene(policy, case)
    if case.startswith("trace-sweep-"):
        from .subscription_queue import sweep_scene
        return sweep_scene(policy, case)
    if case.startswith("trace-rebase-"):
        from .subscription_queue import rebase_scene
        return rebase_scene(policy, case)
    if case.startswith("trace-rotate-"):
        from .answer_signals import rotate_scene
        return rotate_scene(policy, case)
    if case.startswith("trace-fanout-"):
        from .answer_signals import fanout_scene
        return fanout_scene(policy, case)
    if case.startswith("trace-signal-"):
        from .answer_signals import signal_scene
        return signal_scene(policy, case)
    if case.startswith("trace-notify-"):
        from .answer_delivery import notify_scene
        return notify_scene(policy, case)
    if case.startswith("trace-serve-"):
        from .answer_delivery import serve_scene
        return serve_scene(policy, case)
    if case.startswith("trace-seal-"):
        from .answer_delivery import seal_scene
        return seal_scene(policy, case)
    if case.startswith("trace-leader-"):
        from .answer_delivery import leader_scene
        return leader_scene(policy, case)
    if case.startswith("trace-fill-"):
        from .answer_delivery import fill_scene
        return fill_scene(policy, case)
    if case.startswith("trace-audience-"):
        from .answer_delivery import audience_scene
        return audience_scene(policy, case)
    if case.startswith("trace-display-"):
        from .answer_delivery import display_scene
        return display_scene(policy, case)
    if case.startswith("trace-refresh-"):
        from .answer_delivery import refresh_scene
        return refresh_scene(policy, case)
    if case.startswith("trace-remap-"):
        from .reply_staging import remap_scene
        return remap_scene(policy, case)
    if case.startswith("trace-project-"):
        from .reply_staging import projection_scene
        return projection_scene(policy, case)
    if case.startswith("trace-verdict-"):
        from .reply_staging import verdict_scene
        return verdict_scene(policy, case)
    if case.startswith("trace-ruling-"):
        from .reply_staging import ruling_scene
        return ruling_scene(policy, case)
    if case.startswith("trace-stage-"):
        from .reply_staging import staging_scene
        return staging_scene(policy, case)
    if case.startswith("trace-promote-"):
        return promotion_scene(policy, case)
    if case.startswith("trace-restart-"):
        return restart_scene(policy, case)
    if case.startswith(("trace-finish-", "trace-ack-")):
        return finish_scene(policy, case)
    if case.startswith("trace-collect-"):
        return collection_scene(policy, case)
    if case.startswith("trace-dispatch-"):
        return dispatch_scene(policy, case)
    if case.startswith("trace-admit-"):
        return admission_scene(policy, case)
    if case.startswith("trace-scope-"):
        return scope_scene(policy, case)
    if case.startswith("trace-watch-"):
        return watch_scene(policy, case)
    if case.startswith("trace-renew-"):
        return renew_scene(policy, case)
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
