"""只读诊断调度器的本地结算日志。"""

import sqlite3
from contextlib import closing
from dataclasses import dataclass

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


def play(policy, case):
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
