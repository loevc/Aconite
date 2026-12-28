"""只读诊断调度器的本地结算日志。"""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import astuple, dataclass, replace
from threading import Barrier

from .page_inbox import inbox
from .report_verdict import ANSWERS, MIRROR, OPTIONS, PROBE, TIMEOUT, Check, Finding, Schedule, StepResult


@dataclass(frozen=True)
class ResumeState:
    findings: tuple[Finding, ...]
    available: tuple[Check, ...]
    attempted: tuple[str, ...]
    remaining: int
    now: int
    review: bool = False


def create_journal(db):
    db.execute("""CREATE TABLE settlements(
        run_id TEXT NOT NULL, seq INTEGER NOT NULL, tool TEXT NOT NULL,
        tries INTEGER NOT NULL, ended INTEGER NOT NULL, status TEXT NOT NULL,
        kind TEXT, PRIMARY KEY(run_id, seq))""")


def record(db, run_id, seq, tool, tries, ended, status, kind=None):
    db.execute("INSERT INTO settlements VALUES (?, ?, ?, ?, ?, ?, ?)",
               (run_id, seq, tool, tries, ended, status, kind))


def seed(path, case):
    with closing(sqlite3.connect(path)) as db:
        with db:
            create_journal(db)
            record(db, "other", 1, PROBE.name, 1, 15, "conflict")
            if case == "trace-resume-review":
                record(db, "run-7", 1, MIRROR.name, 1, 15, "conflict")
            elif case == "trace-resume-gap":
                record(db, "run-7", 2, PROBE.name, 1, 26, "ok", "drop")
            else:
                record(db, "run-7", 1, MIRROR.name, 2, 21, "ok", "rule")
        # 提交第一项后，下一项结算尚未提交就关闭连接。
        if case in ("trace-resume-demo", "trace-resume-rollback"):
            record(db, "run-7", 2, PROBE.name, 1, 26, "ok", "drop")


CASES = {"trace-resume-demo": (), "trace-resume-rollback": (307,), "trace-resume-review": (307,),
         "trace-resume-gap": (307,), "trace-resume-flow": (300, 301, 306, 307)}


def resume_probe(policy, state):
    if any(h is None for h in (policy.schedule_evidence, policy.weigh_reports, policy.plan_evidence)):
        raise ValueError("需要 LAB-300、301 和 306")
    calls = []

    def plan(label, findings, available, remaining):
        if (label, findings, available, remaining) != ("symptom", state.findings, state.available, state.remaining):
            raise ValueError("重规划没有使用恢复的证据、余额或目录")
        names = policy.plan_evidence("t7", label, findings, available, remaining)
        if names != (PROBE.name,):
            raise ValueError("本轮只需独立探针")
        calls.append("plan")
        return (PROBE,)

    def step(selected, remaining, now):
        if calls != ["plan"] or (selected, remaining, now) != ((PROBE,), 2, 21):
            raise ValueError("不能重复执行已结算的工具")
        calls.append("step")
        return StepResult("ok", PROBE.target, 0, 26)

    result = policy.schedule_evidence(state.findings, state.available, state.remaining, state.now,
                                      lambda facts: policy.weigh_reports("t7", facts), plan, step)
    expected = Schedule("supported", ("supported", (3, 2)), (*state.findings, PROBE.target), (PROBE.name,), 0, 26)
    if calls != ["plan", "step"] or result != expected:
        raise ValueError("续跑结果与已提交的历史不一致")
    return ("续跑仅调用独立探针，余额 0。", ANSWERS[result.verdict[0]])


@dataclass(frozen=True)
class Intent:
    run_id: str
    seq: int
    token: str
    tool: str
    cost: int
    opened: int


def create_intents(db):
    db.execute("""CREATE TABLE intents(
        run_id TEXT PRIMARY KEY NOT NULL, seq INTEGER NOT NULL, token TEXT NOT NULL,
        tool TEXT NOT NULL, cost INTEGER NOT NULL, opened INTEGER NOT NULL)""")


def intents(db):
    return tuple(db.execute("SELECT * FROM intents ORDER BY run_id"))


def claim_once(path, claim, intent, barrier=None):
    with closing(sqlite3.connect(path)) as db:
        if barrier is not None:
            barrier.wait(timeout=5)
        with db:
            db.execute("BEGIN IMMEDIATE")
            query = "SELECT * FROM settlements ORDER BY run_id, seq"
            before = tuple(db.execute(query))
            expected = intents(db)
            outcome = claim(db, intent)
            if not db.in_transaction or tuple(db.execute(query)) != before:
                raise ValueError("登记不得结算或自行结束事务")
            if outcome == "claimed":
                expected = tuple(sorted((*expected, astuple(intent))))
            elif outcome not in ("pending", "conflict", "busy", "stale", "closed"):
                raise ValueError("未知登记结果")
            if intents(db) != expected:
                raise ValueError("登记结果与在途记录不一致")
        return outcome


PROBE_INTENT = Intent("run-7", 2, "p-1", PROBE.name, PROBE.cost, 21)
CASES.update({"trace-claim-demo": (), "trace-claim-repeat": (308,), "trace-claim-conflict": (308,),
              "trace-claim-stale": (308,), "trace-claim-race": (308,), "trace-claim-flow": (307, 308)})


def claim_scene(policy, case):
    if case == "trace-claim-demo":
        return ("执行者 A 提交探针登记后失联。执行者 B 看到一条未结算登记。",
                "A 可能在发出请求前退出，也可能已发出但未收到确认。仅凭登记，B 能直接重发吗？")
    claim = policy.claim_evidence
    if claim is None:
        raise ValueError("需要 LAB-308")
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db:
            create_intents(db)
        ticket = PROBE_INTENT
        expected = (astuple(ticket),)
        if case == "trace-claim-race":
            tickets = (ticket, replace(ticket, token="p-2"))
            barrier = Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(claim_once, path, claim, t, barrier) for t in tickets]
                results = tuple(job.result() for job in jobs)
            if sorted(results) != ["busy", "claimed"]:
                raise ValueError("同一运行只能有一个执行者获得启动资格")
            expected = (astuple(tickets[results.index("claimed")]),)
            trace = [f"两个执行者分别得到 {results[0]} 和 {results[1]}。"]
        elif case == "trace-claim-stale":
            if claim_once(path, claim, replace(ticket, seq=1)) != "stale":
                raise ValueError("旧计划不得占用当前序号")
            expected = ()
            trace = ["计划已过期，需要重新读取结算。"]
        else:
            if claim_once(path, claim, ticket) != "claimed":
                raise ValueError("首次登记失败")
            changed = case == "trace-claim-conflict"
            again = replace(ticket, opened=22) if changed else ticket
            result = claim_once(path, claim, again)
            if result != ("conflict" if changed else "pending"):
                raise ValueError("重启后不得重新授予启动资格")
            trace = [f"登记已提交，重启后得到 {result}。"]
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            if intents(db) != expected:
                raise ValueError("持久化登记与执行者结果不符")
            if case == "trace-claim-flow":
                if policy.replay_evidence is None:
                    raise ValueError("需要 LAB-307")
                state = policy.replay_evidence(db, ticket.run_id, "t7", (TIMEOUT.finding,), OPTIONS, 4, 10)
                if state.remaining != 2 or state.attempted != (MIRROR.name,) or PROBE not in state.available:
                    raise ValueError("在途登记不应计入已结算的费用或工具")
                trace.append(f"结算余额 {state.remaining}，在途预留 {ticket.cost}，暂停派发并核对原调用。")
        return (*trace, f"未结算登记 {len(expected)} 条。")


@dataclass(frozen=True)
class CallResult:
    run_id: str
    token: str
    tool: str
    ended: int
    kind: str


PROBE_RESULT = CallResult("run-7", "p-1", PROBE.name, 26, "pass")
CASES.update({"trace-settle-demo": (), "trace-settle-missing": (309,), "trace-settle-wrong": (309,),
              "trace-settle-repeat": (309,), "trace-settle-fault": (309,), "trace-settle-race": (309,),
              "trace-settle-flow": (307, 308, 309)})


def ledger(db):
    return intents(db), tuple(db.execute("SELECT * FROM settlements ORDER BY run_id, seq"))


def settle_once(path, settle, ticket, lookup, barrier=None):
    # 查询外部结果时不持有 SQLite 写锁。之后仍须在事务内重新核对登记。
    reply = lookup(ticket.run_id, ticket.token)
    if barrier is not None:
        barrier.wait(timeout=5)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        active, rows = ledger(db)
        result = settle(db, ticket, reply)
        if not db.in_transaction:
            raise ValueError("结算事务由调用方结束")
        if result == "settled":
            if astuple(ticket) not in active or reply is None:
                raise ValueError("结算缺少匹配登记或回执")
            active = tuple(row for row in active if row != astuple(ticket))
            row = (ticket.run_id, ticket.seq, ticket.tool, 1, reply.ended, "ok", reply.kind)
            rows = tuple(sorted((*rows, row)))
        elif result not in ("stale", "unknown", "mismatch"):
            raise ValueError("未知结算结果")
        if ledger(db) != (active, rows):
            raise ValueError("结算与在途登记必须一起变更")
        return result


def settle_scene(policy, case):
    if case == "trace-settle-demo":
        return ("探针登记已提交，发送端重启。第一次查询查不到结果，第二次找到原调用的通过记录。",
                "如果两个恢复者都查到了这份记录，能否各自结算一次？")
    settle = policy.settle_evidence
    if settle is None:
        raise ValueError("需要 LAB-309")
    ticket = PROBE_INTENT
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            create_intents(db)
            if case != "trace-settle-flow":
                db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(ticket))
            if case == "trace-settle-fault":
                db.execute("""CREATE TRIGGER refuse_release BEFORE DELETE ON intents
                    BEGIN SELECT RAISE(ABORT, 'release failed'); END""")
        if case == "trace-settle-flow":
            if policy.claim_evidence is None or policy.replay_evidence is None:
                raise ValueError("需要 LAB-307 和 LAB-308")
            if claim_once(path, policy.claim_evidence, ticket) != "claimed":
                raise ValueError("缺少已提交的调用登记")
        with closing(sqlite3.connect(path)) as db:
            before = ledger(db)
        remote = {(ticket.run_id, ticket.token): PROBE_RESULT}

        def lookup(run_id, token):
            return remote.get((run_id, token))

        if case == "trace-settle-race":
            barrier = Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(settle_once, path, settle, ticket, lookup, barrier) for _ in range(2)]
                outcomes = sorted(job.result() for job in jobs)
            if outcomes != ["settled", "stale"]:
                raise ValueError("两个恢复者只能有一个结算成功")
            trace = ["两个恢复者都拿到原回执，只有一方成功结算。"]
        elif case == "trace-settle-fault":
            try:
                settle_once(path, settle, ticket, lookup)
            except sqlite3.IntegrityError as exc:
                if str(exc) != "release failed":
                    raise
            else:
                raise ValueError("删除登记失败时必须传播异常")
            with closing(sqlite3.connect(path)) as db:
                if ledger(db) != before:
                    raise ValueError("故障后仍有部分结算")
            return ("模拟清除登记失败，事务已回滚，原登记仍在。",)
        else:
            trace = []
            if case in ("trace-settle-missing", "trace-settle-flow"):
                remote.clear()
                if settle_once(path, settle, ticket, lookup) != "unknown":
                    raise ValueError("未查到回执时保留登记")
                trace.append("暂未查到原回执，不重发。")
                if case == "trace-settle-missing":
                    return tuple(trace)
                remote[ticket.run_id, ticket.token] = PROBE_RESULT
            if case == "trace-settle-wrong":
                remote[ticket.run_id, ticket.token] = replace(PROBE_RESULT, token="other")
                if settle_once(path, settle, ticket, lookup) != "mismatch":
                    raise ValueError("错配回执不能结算")
                return ("调用编号不匹配，保留登记等待复核。",)
            if (settle_once(path, settle, ticket, lookup) != "settled"
                    or settle_once(path, settle, ticket, lookup) != "stale"):
                raise ValueError("重复核对不得重复结算")
            trace.append("原调用已结算，重投得到 stale。")
        if case == "trace-settle-flow":
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
                state = policy.replay_evidence(db, ticket.run_id, "t7", (TIMEOUT.finding,), OPTIONS, 4, 10)
                facts = (TIMEOUT.finding, MIRROR.target, replace(PROBE.target, kind="pass"))
                if (state.findings, state.remaining, state.now) != (facts, 0, 26):
                    raise ValueError("回放必须保留实际结果且只扣一次费用")
            trace.append("回放得到 pass，结算余额 0。")
        return tuple(trace)


@dataclass(frozen=True)
class PollResult:
    reason: str
    times: tuple[int, ...]
    resume_at: int | None = None


POLLS = {
    # 次数上限、截止时刻、期望核对轨迹
    "trace-poll-later": (3, 40, PollResult("settled", (27, 32, 34))),
    "trace-poll-limit": (2, 40, PollResult("limit", (27, 32), 34)),
    "trace-poll-deadline": (3, 32, PollResult("deadline", (27,), 32)),
    "trace-poll-peer": (3, 40, PollResult("reload", (27,))),
    "trace-poll-race": (3, 40, PollResult("reload", (27, 32))),
    "trace-poll-wrong": (3, 40, PollResult("review", (27,))),
}
CASES["trace-poll-demo"] = ()
CASES.update({name: (309, 310) for name in POLLS})


def poll_scene(policy, case):
    if case == "trace-poll-demo":
        return ("第 27 刻核对原调用，服务端建议第 32 刻再查。第 30 刻，另一位恢复者提交了结算。",
                "唤醒时应先查哪张本地表？如果对方在你查询远程结果期间才提交呢？")
    if policy.poll_evidence is None or policy.settle_evidence is None:
        raise ValueError("需要 LAB-309 和 LAB-310")
    limit, deadline, expected = POLLS[case]
    ticket = PROBE_INTENT
    times, checks, trace = [], [], []
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            create_intents(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(ticket))

        def peer():
            status = settle_once(path, policy.settle_evidence, ticket, lambda *_: PROBE_RESULT)
            if status != "settled":
                raise ValueError("另一位恢复者未能结算")
            trace.append("另一位恢复者已提交结算。")

        def current():
            if len(checks) != len(times):
                raise ValueError("每轮只读取一次本地登记")
            checks.append(len(times))
            if case == "trace-poll-peer" and len(times) == 1:
                peer()
            with closing(sqlite3.connect(path)) as db:
                row = db.execute("SELECT * FROM intents WHERE run_id=?", (ticket.run_id,)).fetchone()
            return Intent(*row) if row else None

        def poll(original, at):
            if (original != ticket or len(checks) != len(times) + 1 or len(times) >= len(expected.times)
                    or type(at) is not int or at != expected.times[len(times)]):
                raise ValueError("核对前须确认登记、调用身份与下次查询时刻")
            times.append(at)

            def lookup(run_id, token):
                if (run_id, token) != (ticket.run_id, ticket.token):
                    raise ValueError("不得更换原调用编号")
                if case == "trace-poll-wrong":
                    return replace(PROBE_RESULT, token="wrong")
                if case == "trace-poll-race" and at == 32:
                    peer()
                    return PROBE_RESULT
                return PROBE_RESULT if at >= 34 else None

            status = settle_once(path, policy.settle_evidence, original, lookup)
            trace.append(f"第 {at} 刻核对 {status}")
            return status, 32 if status == "unknown" and at == 27 else None

        result = policy.poll_evidence(ticket, 27, deadline, limit, current, poll)
        if (result != expected or tuple(times) != expected.times
                or len(checks) != len(times) + int(case == "trace-poll-peer")):
            raise ValueError("核对次数、恢复时刻或停止原因不一致")
        with closing(sqlite3.connect(path)) as db:
            active, rows = ledger(db)
        completed = expected.reason in ("settled", "reload")
        probe_rows = tuple(row for row in rows if row[:2] == (ticket.run_id, ticket.seq))
        saved = (ticket.run_id, ticket.seq, ticket.tool, 1, 26, "ok", "pass")
        if (active, probe_rows) != (((), (saved,)) if completed else ((astuple(ticket),), ())):
            raise ValueError("核对不能重复结算或提前释放登记")
        suffix = f"，最早第 {result.resume_at} 刻继续" if result.resume_at is not None else ""
        return (*trace, f"停止原因 {result.reason}{suffix}，未重发工具请求。")


def create_wakeups(db):
    db.execute("""CREATE TABLE wakeups(
        run_id TEXT NOT NULL, token TEXT NOT NULL, resume_at INTEGER NOT NULL,
        PRIMARY KEY(run_id, token))""")
    db.execute("""CREATE TRIGGER clear_wakeup AFTER DELETE ON intents
        BEGIN DELETE FROM wakeups WHERE run_id=OLD.run_id AND token=OLD.token; END""")


def wakeups(db):
    return tuple(db.execute("SELECT * FROM wakeups ORDER BY run_id, token"))


def due(path, now):
    with closing(sqlite3.connect(path)) as db:
        rows = db.execute("""SELECT i.* FROM intents i JOIN wakeups w USING(run_id, token)
            WHERE w.resume_at <= ? ORDER BY w.resume_at, i.run_id""", (now,))
        return tuple(Intent(*row) for row in rows)


def defer_once(path, defer, ticket, result, barrier=None):
    if barrier is not None:
        barrier.wait(timeout=5)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        before = ledger(db)
        original = wakeups(db)
        status = defer(db, ticket, result)
        if not db.in_transaction or ledger(db) != before:
            raise ValueError("续查安排不得更改登记、结算或结束事务")
        if status == "saved":
            key = ticket.run_id, ticket.token
            others = [row for row in original if row[:2] != key]
            original = tuple(sorted([*others, (*key, result.resume_at)]))
        elif status not in ("kept", "stale"):
            raise ValueError("未知续查结果")
        if wakeups(db) != original:
            raise ValueError("续查安排与返回结果不符")
        return status


CASES.update({"trace-wake-demo": (), "trace-wake-restart": (311,), "trace-wake-race": (311,),
              "trace-wake-stale": (311,), "trace-wake-flow": (309, 310, 311)})


def wake_scene(policy, case):
    if case == "trace-wake-demo":
        return ("两位恢复者分别收到最早第 32 刻和第 39 刻续查的建议。较早的建议最后才提交。",
                "第 35 刻重启后，应当查询原调用还是继续等待？")
    defer = policy.defer_evidence
    if defer is None:
        raise ValueError("需要 LAB-311")
    ticket = PROBE_INTENT
    early = PollResult("limit", (27,), 32)
    late = PollResult("deadline", (29,), 39)
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            create_intents(db)
            create_wakeups(db)
            db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(ticket))
        if case == "trace-wake-stale":
            if defer_once(path, defer, replace(ticket, token="old"), late) != "stale":
                raise ValueError("旧调用不能安排当前登记的续查")
            return ("过期调用未创建续查安排。",)
        if case == "trace-wake-flow":
            if policy.poll_evidence is None or policy.settle_evidence is None:
                raise ValueError("需要 LAB-309 和 LAB-310")
            queries = []

            def current():
                with closing(sqlite3.connect(path)) as db:
                    row = db.execute("SELECT * FROM intents WHERE run_id=?", (ticket.run_id,)).fetchone()
                return Intent(*row) if row else None

            def poll(original, at):
                if original != ticket or at not in (27, 32):
                    raise ValueError("核对身份或时刻错误")
                queries.append(at)
                reply = PROBE_RESULT if at == 32 else None
                status = settle_once(path, policy.settle_evidence, original, lambda *_: reply)
                return status, 32 if at == 27 else None

            paused = policy.poll_evidence(ticket, 27, 40, 1, current, poll)
            if paused != early or defer_once(path, defer, ticket, paused) != "saved":
                raise ValueError("未保存首轮续查安排")
            ready = due(path, 32)
            if due(path, 31) or ready != (ticket,):
                raise ValueError("重启后没有遵守最早续查时刻")
            final = policy.poll_evidence(ready[0], 32, 40, 1, current, poll)
            if final != PollResult("settled", (32,)) or queries != [27, 32]:
                raise ValueError("应在第 32 刻核对并结算")
            if defer_once(path, defer, ticket, late) != "stale":
                raise ValueError("已结算的登记不得被迟到写入重新唤醒")
            with closing(sqlite3.connect(path)) as db:
                if wakeups(db) or intents(db):
                    raise ValueError("结算后不应残留登记或续查安排")
            return ("第 31 刻仍等待，第 32 刻核对成功。", "结算已清除续查安排，迟到写入得到 stale。")
        if case == "trace-wake-race":
            barrier = Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(defer_once, path, defer, ticket, result, barrier) for result in (early, late)]
                statuses = tuple(job.result() for job in jobs)
            if statuses not in (("saved", "saved"), ("kept", "saved")):
                raise ValueError("并发提交必须保留较晚的时刻")
        else:
            statuses = tuple(defer_once(path, defer, ticket, r) for r in (late, early, late))
            if statuses != ("saved", "kept", "kept"):
                raise ValueError("迟到或重复写入不得提前续查")
        if due(path, 38) or due(path, 39) != (ticket,):
            raise ValueError("续查边界应为第 39 刻")
        return (f"提交结果 {statuses}", "重开数据库，第 38 刻等待，第 39 刻可查。")


def play(policy, case):
    if case.startswith("trace-wake-"):
        return wake_scene(policy, case)
    if case.startswith("trace-poll-"):
        return poll_scene(policy, case)
    if case.startswith("trace-settle-"):
        return settle_scene(policy, case)
    if case.startswith("trace-claim-"):
        return claim_scene(policy, case)
    with inbox() as path:
        seed(path, case)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            if case == "trace-resume-demo":
                rows = db.execute("SELECT tool, tries FROM settlements WHERE run_id='run-7'").fetchall()
                return (f"重新打开数据库，本次运行有 {len(rows)} 条已提交结算，{rows[0][0]} 尝试了 {rows[0][1]} 次。",
                        "初始预算 4，每次网关调用花 1。未提交的探针结算会影响恢复余额吗？")
            if policy.replay_evidence is None:
                raise ValueError("需要 LAB-307")
            try:
                state = policy.replay_evidence(db, "run-7", "t7", (TIMEOUT.finding,), OPTIONS, 4, 10)
            except ValueError:
                if case != "trace-resume-gap" or not db.in_transaction:
                    raise
                return ("发现序号缺口，停止恢复。",)
            if not db.in_transaction or case == "trace-resume-gap":
                raise ValueError("必须保留读事务并拒绝日志缺口")
        review = case == "trace-resume-review"
        facts = (TIMEOUT.finding,) if review else (TIMEOUT.finding, MIRROR.target)
        expected = ResumeState(facts, tuple(c for c in OPTIONS if c != MIRROR), (MIRROR.name,),
                               3 if review else 2, 15 if review else 21, review)
        if state != expected:
            raise ValueError("恢复结果与已提交的结算不一致")
        summary = f"已尝试 {state.attempted}，余额 {state.remaining}，时刻 {state.now}。"
        if state.review:
            return (summary, "历史回执冲突，等待复核。")
        if case == "trace-resume-flow":
            return (summary, *resume_probe(policy, state))
        return (summary,)
