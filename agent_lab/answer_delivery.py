"""本地回答发布实验。用两个 SQLite 连接复现生成与发布之间的证据变化。"""

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass

from .page_inbox import inbox
from .report_verdict import ANSWERS, DROP, PASS, RULE, TIMEOUT, Finding

Verdict = tuple[str, tuple[int, ...]]


@dataclass(frozen=True)
class AnswerView:
    version: int
    slots: tuple[tuple[int, Finding | None], ...]


def initialize(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE views(id INTEGER PRIMARY KEY, version INTEGER NOT NULL)")
        db.execute("INSERT INTO views VALUES (1, 7)")
        db.execute("CREATE TABLE visibility(number INTEGER PRIMARY KEY, allowed INTEGER NOT NULL)")
        db.executemany("INSERT INTO visibility VALUES (?,?)", [(8, 1), (71, 1), (42, 1), (63, 0)])
        db.execute("""CREATE TRIGGER advance_view AFTER UPDATE OF allowed ON visibility
                      WHEN OLD.allowed != NEW.allowed BEGIN
                      UPDATE views SET version=version+1 WHERE id=1;
                      END""")
        db.execute("CREATE TABLE answers(version INTEGER PRIMARY KEY, label TEXT, refs TEXT)")


def view_snapshot(db):
    version, = db.execute("SELECT version FROM views WHERE id=1").fetchone()
    visible = dict(db.execute("SELECT number, allowed FROM visibility"))
    source = ((8, TIMEOUT), (71, RULE), (42, DROP), (63, PASS))
    return AnswerView(version, tuple((n, item.finding if visible[n] else None) for n, item in source))


def read_view(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN")
        return view_snapshot(db)


def publish(path, version, verdict):
    label, refs = verdict
    with closing(sqlite3.connect(path)) as db, db:
        result = db.execute("""INSERT INTO answers SELECT version, ?, ? FROM views
                               WHERE id=1 AND version=?""", (label, json.dumps(refs), version))
        return result.rowcount == 1


def refresh_scene(policy, case):
    demo = case == "trace-refresh-demo"
    flow = case == "trace-refresh-flow"
    churn = case == "trace-refresh-churn"
    if not demo and policy.refresh_answer is None:
        raise ValueError("需要 LAB-329")
    if flow and (policy.remap_verdict is None or policy.weigh_reports is None):
        raise ValueError("需要 LAB-300、328、329")
    initial = ("supported", (42, 71))
    revised = ("conflict", (42, 63)) if flow else ("symptom", (8,))
    with inbox() as path:
        initialize(path)
        reads, drafts, attempts = [], [], []

        def read():
            if len(reads) != len(attempts) or len(reads) >= 2:
                raise ValueError("每轮只允许读取一个快照")
            view = read_view(path)
            reads.append(view)
            return view

        def draft(view):
            if len(reads) != len(drafts) + 1 or view != reads[-1]:
                raise ValueError("必须用本轮新快照生成一次回答")
            verdict = initial if view.version == 7 else revised
            if flow:
                verdict = policy.remap_verdict("t7", view.slots, policy.weigh_reports)
            drafts.append(verdict)
            return verdict

        def submit(version, verdict):
            if (len(drafts) != len(attempts) + 1 or version != reads[-1].version
                    or verdict != drafts[-1] or verdict != (initial if version == 7 else revised)):
                raise ValueError("回答和引用必须来自同一版本")
            if not attempts or churn:
                with closing(sqlite3.connect(path)) as writer, writer:
                    writer.execute("UPDATE visibility SET allowed=1-allowed WHERE number=?", (63 if flow else 42,))
            accepted = publish(path, version, verdict)
            attempts.append(accepted)
            return accepted

        if demo:
            view = read()
            submit(view.version, draft(view))
            return (f"版本 7 的草稿引用 #42 和 #71。#42 撤权后版本变为 {read_view(path).version}。",
                    f"旧草稿写入成功 {attempts[0]}。只删除 #42 能保留原来的归因吗？")
        outcome = policy.refresh_answer(2, read, draft, submit)
        with closing(sqlite3.connect(path)) as db:
            rows = db.execute("SELECT * FROM answers").fetchall()
        if attempts != [False, not churn] or outcome != ("deferred" if churn else "published"):
            raise ValueError("检查重算次数和最终状态")
        if churn:
            if rows:
                raise ValueError("版本持续变化时不能留下回答")
            return ("两轮均遇到版本变化，暂缓展示，未写入草稿",)
        if rows != [(8, revised[0], json.dumps(revised[1]))]:
            raise ValueError("只能保留通过版本检查的新回答")
        return (ANSWERS[revised[0]], "当前引用 " + "、".join(f"#{n}" for n in revised[1]))


def display_scene(policy, case):
    flow = case == "trace-display-flow"
    demo = case == "trace-display-demo"
    if not demo and policy.display_answer is None:
        raise ValueError("需要 LAB-330")
    if flow and any(h is None for h in (policy.refresh_answer, policy.remap_verdict, policy.weigh_reports)):
        raise ValueError("需要 LAB-300、328–330")
    with inbox() as path:
        initialize(path)
        publish(path, 7, ("supported", (42, 71)))
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("UPDATE visibility SET allowed=0 WHERE number=42")
            if case == "trace-display-invalid":
                db.execute("INSERT INTO answers VALUES (8, 'symptom', '[8.0]')")
            if case == "trace-display-drift":
                db.execute("INSERT INTO answers VALUES (8, 'insufficient', '[]')")
        if demo:
            with closing(sqlite3.connect(path)) as db:
                saved, = db.execute("SELECT MAX(version) FROM answers").fetchone()
                return (f"最新回答版本 {saved}，当前证据版本 {view_snapshot(db).version}。",
                        "旧回答仍保存在库中。打开历史工单时，可以直接取最新一条吗？")

        def draft(view):
            return policy.remap_verdict("t7", view.slots, policy.weigh_reports)

        def inspect(expected_calls):
            calls = []
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
                current = view_snapshot(db)

                def verify(view):
                    calls.append(view)
                    return draft(view) if flow else ("symptom", (8,))

                result = policy.display_answer(db, current, verify)
                if calls != [current] * expected_calls or not db.in_transaction or db.total_changes:
                    raise ValueError("检查只读事务和重算次数")
                return result

        if inspect(int(case == "trace-display-drift")) is not None:
            raise ValueError("不得展示过期、损坏或未经证实的回答")
        if not flow:
            return ("当前没有可展示的回答，未回退到旧版本",)
        result = policy.refresh_answer(1, lambda: read_view(path), draft,
                                       lambda version, verdict: publish(path, version, verdict))
        if result != "published" or inspect(1) != ("symptom", (8,)):
            raise ValueError("应重新发布并核验当前版本的症状回答")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("UPDATE visibility SET allowed=1 WHERE number=42")
        if inspect(0) is not None:
            raise ValueError("恢复授权也不能复用历史回答")
        return ("撤权后隐藏旧回答", ANSWERS["symptom"], "引用 #8", "恢复授权后等待新版本")
