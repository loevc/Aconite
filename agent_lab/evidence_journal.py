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


def play(policy, case):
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
