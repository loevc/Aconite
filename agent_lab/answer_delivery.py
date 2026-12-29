"""本地回答发布实验。用两个 SQLite 连接复现生成与发布之间的证据变化。"""

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import dataclass
from threading import Barrier, Condition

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


@dataclass(frozen=True)
class Audience:
    tenant: str
    viewer: str
    ticket: str


def create_audiences(db):
    db.execute("""CREATE TABLE answer_grants(
        tenant TEXT NOT NULL, viewer TEXT NOT NULL, ticket TEXT NOT NULL,
        epoch INTEGER NOT NULL, version INTEGER NOT NULL, enabled INTEGER NOT NULL,
        PRIMARY KEY(tenant, viewer, ticket))""")
    db.execute("""CREATE TABLE answer_index(
        entry INTEGER PRIMARY KEY, tenant TEXT NOT NULL, viewer TEXT NOT NULL, ticket TEXT NOT NULL,
        epoch INTEGER NOT NULL, version INTEGER NOT NULL,
        UNIQUE(tenant, viewer, ticket, epoch, version))""")


def audience_scene(policy, case):
    if case == "trace-audience-demo":
        return ("同一工单，甲和乙的证据版本都是 7。甲能看到丢包和规则，乙只能看到超时。",
                "如果缓存只用工单号和版本号，乙会读到谁的回答？重新授权后还能复用旧条目吗？")
    if policy.audience_answer is None:
        raise ValueError("需要 LAB-331")
    flow = case == "trace-audience-flow"
    if flow and (policy.weigh_reports is None or policy.remap_verdict is None):
        raise ValueError("需要 LAB-300 和 LAB-328")
    alice = Audience("北", "甲", "T7")
    bob = Audience("北", "乙", "T7")
    records = [(91, "南", "乙", "T7"), (52, "北", "乙", "T8"),
               (37, "北", "甲", "T7"), (86, "北", "乙", "T7")]
    private = ("supported", (42, 71))
    limited = ("symptom", (8,))
    with inbox() as path:
        with closing(sqlite3.connect(path)) as db, db:
            create_audiences(db)
            for entry, tenant, viewer, ticket in records:
                db.execute("INSERT INTO answer_grants VALUES (?,?,?,3,7,1)", (tenant, viewer, ticket))
                db.execute("INSERT INTO answer_index VALUES (?,?,?,?,3,7)", (entry, tenant, viewer, ticket))

        def read(who, epoch, expected_entry, expected_result):
            calls = []
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")

                def open_entry(entry):
                    if calls or expected_entry is None or entry != expected_entry:
                        raise ValueError("禁止打开其他用户、其他工单或过期授权的缓存")
                    calls.append(entry)
                    slots = ((8, TIMEOUT.finding), (71, RULE.finding if entry == 37 else None),
                             (42, DROP.finding if entry == 37 else None))
                    if flow:
                        return policy.remap_verdict("t7", slots, policy.weigh_reports)
                    return private if entry == 37 else limited

                result = policy.audience_answer(db, who, epoch, 7, open_entry)
                if not db.in_transaction or db.total_changes or calls != ([] if expected_entry is None else [expected_entry]):
                    raise ValueError("检查只读快照与打开次数")
                if result != expected_result:
                    raise ValueError("不得修改或复用其他用户的回答")
                return result

        if case == "trace-audience-regrant":
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE answer_grants SET enabled=0 WHERE tenant='北' AND viewer='乙' AND ticket='T7'")
            read(bob, 3, None, None)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE answer_grants SET enabled=1, epoch=4 WHERE tenant='北' AND viewer='乙' AND ticket='T7'")
            read(bob, 3, None, None)
            read(bob, 4, None, None)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("INSERT INTO answer_index VALUES (99,'北','乙','T7',4,7)")
            read(bob, 4, 99, limited)
            return ("撤权、旧会话、新授权未填充均未打开缓存，新条目到达后才恢复读取",)
        one = read(alice, 3, 37, private)
        two = read(bob, 3, 86, limited)
        return ("甲的模拟视图 " + ANSWERS[one[0]], "乙的模拟视图 " + ANSWERS[two[0]])


def create_payloads(db):
    db.execute("""CREATE TABLE answer_payloads(
        entry INTEGER PRIMARY KEY REFERENCES answer_index(entry),
        label TEXT NOT NULL, refs TEXT NOT NULL)""")


def fill_scene(policy, case):
    if case == "trace-fill-demo":
        return ("甲开始生成回答时授权代次为 3。期间授权撤销又恢复，证据版本仍是 7。",
                "甲的新会话已经取得第 4 代授权。旧草稿还能写入缓存吗？")
    if policy.fill_answer is None:
        raise ValueError("需要 LAB-332")
    who = Audience("北", "甲", "T7")
    verdict = ("supported", (42, 71))
    rival = ("conflict", (42, 63))
    with inbox() as path:
        with closing(sqlite3.connect(path)) as db, db:
            create_audiences(db)
            create_payloads(db)
            db.execute("INSERT INTO answer_grants VALUES ('北','甲','T7',3,7,1)")
            db.execute("INSERT INTO answer_index VALUES (80,'北','乙','T7',3,7)")
            db.execute("INSERT INTO answer_payloads VALUES (80,'symptom','[8]')")
            if case == "trace-fill-rollback":
                db.execute("""CREATE TRIGGER reject_payload BEFORE INSERT ON answer_payloads
                              BEGIN SELECT RAISE(ABORT,'payload fault'); END""")
        if case == "trace-fill-regrant":
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE answer_grants SET enabled=0")
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE answer_grants SET enabled=1, epoch=4")

        def save(draft, barrier=None):
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA foreign_keys=ON")
                if barrier is not None:
                    barrier.wait(timeout=5)
                db.execute("BEGIN IMMEDIATE")
                result = policy.fill_answer(db, who, 3, 7, draft)
                if not db.in_transaction or db.total_changes != (2 if result == "stored" else 0):
                    raise ValueError("只允许首次写入索引和内容，事务由调用方管理")
                return result

        expected = None
        if case == "trace-fill-race":
            barrier = Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(save, draft, barrier) for draft in (verdict, rival)]
                outcomes = [job.result() for job in jobs]
            if sorted(outcomes) != ["conflict", "stored"]:
                raise ValueError("不同内容不能覆盖同一缓存键")
            expected = (verdict, rival)[outcomes.index("stored")]
            if save(expected) != "duplicate":
                raise ValueError("重复提交应识别为已存储")
            line = "两名写入者仅一人成功，重放未改写内容"
        elif case == "trace-fill-regrant":
            if save(verdict) != "stale":
                raise ValueError("旧代次不得填充新会话的缓存")
            line = "证据版本相同，旧授权草稿仍被拒绝"
        elif case == "trace-fill-rollback":
            try:
                save(verdict)
            except sqlite3.IntegrityError as exc:
                if str(exc) != "payload fault":
                    raise
            else:
                raise ValueError("内容写入异常必须传播")
            line = "内容写入中断，索引同步回滚"
        else:
            if policy.audience_answer is None:
                raise ValueError("需要 LAB-331")
            if save(verdict) != "stored":
                raise ValueError("首次写入未完成")
            expected = verdict
            line = "重连后按读者身份打开新缓存"
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            index = dict((row[0], row[1:]) for row in db.execute("SELECT * FROM answer_index"))
            bodies = {key: (label, raw) for key, label, raw in db.execute("SELECT * FROM answer_payloads")}
            if index.pop(80, None) != ("北", "乙", "T7", 3, 7) or bodies.pop(80, None) != ("symptom", "[8]"):
                raise ValueError("其他读者的条目被修改")
            if expected is None:
                if index or bodies:
                    raise ValueError("失败后遗留部分缓存")
            else:
                if list(index.values()) != [("北", "甲", "T7", 3, 7)]:
                    raise ValueError("缓存索引范围不符")
                entry = next(iter(index))
                if bodies != {entry: (expected[0], json.dumps(expected[1]))}:
                    raise ValueError("索引和内容不匹配")
                if case == "trace-fill-flow":
                    opened = []

                    def load(key):
                        if key != entry or opened:
                            raise ValueError("只能打开本次生成的条目一次")
                        opened.append(key)
                        label, raw = bodies[key]
                        return label, tuple(json.loads(raw))

                    if policy.audience_answer(db, who, 3, 7, load) != expected or opened != [entry]:
                        raise ValueError("读取结果与写入内容不符")
        return (line,)


@dataclass(frozen=True)
class GenerationLease:
    worker: str
    generation: int
    expires: int


def create_generations(db):
    db.execute("""CREATE TABLE answer_generations(
        tenant TEXT NOT NULL, viewer TEXT NOT NULL, ticket TEXT NOT NULL,
        epoch INTEGER NOT NULL, version INTEGER NOT NULL, worker TEXT NOT NULL,
        generation INTEGER NOT NULL, expires INTEGER NOT NULL,
        PRIMARY KEY(tenant, viewer, ticket, epoch, version))""")


def leader_scene(policy, case):
    if case == "trace-leader-demo":
        return ("甲的两个窗口同时打开工单，乙也打开同一工单。三个请求都未命中缓存。",
                "若三个窗口的证据版本相同，哪些请求可以等同一份回答？")
    if policy.claim_generation is None:
        raise ValueError("需要 LAB-333")
    alice, bob = Audience("北", "甲", "T7"), Audience("北", "乙", "T7")
    with inbox() as path:
        with closing(sqlite3.connect(path)) as db, db:
            create_audiences(db)
            create_payloads(db)
            create_generations(db)
            db.executemany("INSERT INTO answer_grants VALUES ('北',?,'T7',3,7,1)", [("甲",), ("乙",)])

        def claim(who, worker, now, barrier=None):
            with closing(sqlite3.connect(path)) as db, db:
                if barrier is not None:
                    barrier.wait(timeout=5)
                db.execute("BEGIN IMMEDIATE")
                result = policy.claim_generation(db, who, 3, 7, worker, now, 5)
                if not db.in_transaction or db.total_changes != int(isinstance(result, GenerationLease)):
                    raise ValueError("只有获得生成权时才能改动一行")
                return result

        def verify(rows):
            with closing(sqlite3.connect(path)) as db:
                actual = set(db.execute("SELECT * FROM answer_generations"))
                if actual != {("北", viewer, "T7", 3, 7, lease.worker, lease.generation, lease.expires)
                              for viewer, lease in rows}:
                    raise ValueError("数据库租约与返回的生成权不一致")

        if case in ("trace-leader-race", "trace-leader-split"):
            split = case == "trace-leader-split"
            barrier = Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(claim, alice, "A", 10, barrier),
                        pool.submit(claim, bob if split else alice, "B", 10, barrier)]
                results = [job.result() for job in jobs]
            a, b = GenerationLease("A", 1, 15), GenerationLease("B", 1, 15)
            if split:
                if results != [a, b]:
                    raise ValueError("不同读者不能共享生成租约")
                verify([("甲", a), ("乙", b)])
                return ("相同工单与版本，两个读者分别获得生成权",)
            if results not in ([a, "wait"], ["wait", b]):
                raise ValueError("相同范围只能有一个生成者")
            verify([("甲", a if results[0] == a else b)])
            return ("同一读者两个并发请求，一方生成，另一方等待",)

        first = GenerationLease("A", 1, 15)
        if claim(alice, "A", 10) != first:
            raise ValueError("首次领取失败")
        if case == "trace-leader-expiry":
            fresh = GenerationLease("A", 2, 20)
            if claim(alice, "A", 14) != "wait" or claim(alice, "A", 15) != fresh:
                raise ValueError("同名执行者必须等到到期并更换代次")
            verify([("甲", fresh)])
            return ("第 14 刻仍等待，第 15 刻同名执行者以第 2 代接管",)
        if policy.fill_answer is None:
            raise ValueError("需要 LAB-332")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if policy.fill_answer(db, alice, 3, 7, ("symptom", (8,))) != "stored":
                raise ValueError("模拟生成后未成功写入缓存")
        if claim(alice, "B", 12) != "ready":
            raise ValueError("已有完整缓存时不应继续等待")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("UPDATE answer_grants SET enabled=0 WHERE viewer='甲'")
        if claim(alice, "B", 13) != "stale":
            raise ValueError("授权检查必须优先于命中缓存")
        verify([("甲", first)])
        return ("缓存就绪后停止等待，撤权后不再透露缓存状态",)


@dataclass(frozen=True)
class GenerationClaim:
    who: Audience
    epoch: int
    version: int
    lease: GenerationLease


def seal_scene(policy, case):
    if case == "trace-seal-demo":
        return ("第 15 刻，同名执行者接管了生成任务。第 16 刻，两份不同草稿同时竞争空缓存。",
                "如果只检查读者授权和缓存是否为空，哪一份草稿会被保留？")
    race, fault = case == "trace-seal-race", case == "trace-seal-rollback"
    if policy.seal_generation is None:
        raise ValueError("需要 LAB-334")
    if (race or fault) and policy.fill_answer is None:
        raise ValueError("需要 LAB-332")
    if race and policy.claim_generation is None:
        raise ValueError("需要 LAB-333")
    who = Audience("北", "甲", "T7")
    old = GenerationClaim(who, 3, 7, GenerationLease("A", 1, 15))
    current = GenerationClaim(who, 3, 7, GenerationLease("A", 2, 20))
    draft = ("symptom", (8,))
    with inbox() as path:
        with closing(sqlite3.connect(path)) as db, db:
            create_audiences(db)
            create_payloads(db)
            create_generations(db)
            db.execute("INSERT INTO answer_grants VALUES ('北','甲','T7',3,7,1)")
            db.execute("INSERT INTO answer_generations VALUES ('北','甲','T7',3,7,'A',1,15)")
            if not race:
                db.execute("UPDATE answer_generations SET generation=2,expires=20")
            if case == "trace-seal-stale":
                db.execute("UPDATE answer_grants SET epoch=4")
            if fault:
                db.execute("""CREATE TRIGGER fail_seal BEFORE UPDATE ON answer_generations
                              WHEN EXISTS(SELECT 1 FROM answer_payloads)
                              BEGIN SELECT RAISE(ABORT,'seal interrupted'); END""")
        if race:
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                if policy.claim_generation(db, who, 3, 7, "A", 15, 5) != current.lease:
                    raise ValueError("接管没有生成新代次")

        calls = []

        def submit(claim, answer, barrier=None):
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA foreign_keys=ON")
                if barrier is not None:
                    barrier.wait(timeout=5)
                db.execute("BEGIN IMMEDIATE")

                def fill(conn, reader, epoch, version, verdict):
                    if (conn is not db or not db.in_transaction or db.total_changes or calls
                            or claim != current or (reader, epoch, version, verdict) != (who, 3, 7, draft)
                            or case == "trace-seal-stale"):
                        raise ValueError("失效或重复的草稿进入写入回调")
                    calls.append(claim)
                    if race or fault:
                        return policy.fill_answer(db, reader, epoch, version, verdict)
                    return "duplicate"

                outcome = policy.seal_generation(db, claim, 16, answer, fill)
                if not db.in_transaction or db.total_changes != {"stored": 3, "duplicate": 1}.get(outcome, 0):
                    raise ValueError("写入范围或事务边界不符")
                return outcome

        if race:
            barrier = Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as pool:
                late = pool.submit(submit, old, ("supported", (42, 71)), barrier)
                fresh = pool.submit(submit, current, draft, barrier)
                if (late.result(), fresh.result()) != ("fenced", "stored"):
                    raise ValueError("只有当前代次能写入")
            line = "两个同名执行者并发提交，只有第 2 代写入缓存"
        elif fault:
            try:
                submit(current, draft)
            except sqlite3.IntegrityError as exc:
                if str(exc) != "seal interrupted":
                    raise
            else:
                raise ValueError("租约结束时的异常必须传播")
            line = "结束租约失败，缓存与租约一起回滚"
        elif case == "trace-seal-stale":
            if submit(current, draft) != "stale":
                raise ValueError("授权已换代")
            line = "租约仍在有效期内，授权换代后拒绝写入"
        else:
            if (submit(current, draft), submit(current, draft)) != ("duplicate", "fenced"):
                raise ValueError("重复内容也应结束本次生成权")
            line = "模拟命中相同内容，结束租约后拒绝重放"
        with closing(sqlite3.connect(path)) as db:
            expires = 20 if fault or case == "trace-seal-stale" else 16
            if list(db.execute("SELECT * FROM answer_generations")) != [("北", "甲", "T7", 3, 7, "A", 2, expires)]:
                raise ValueError("租约代次或结束时刻不符")
            expected = [("北", "甲", "T7", 3, 7, "symptom", "[8]")] if race else []
            saved = list(db.execute("""SELECT tenant,viewer,ticket,epoch,version,label,refs
                                       FROM answer_index LEFT JOIN answer_payloads USING(entry)"""))
            if saved != expected or len(calls) != int(case != "trace-seal-stale"):
                raise ValueError("缓存或回调次数不符")
        return (line,)


def serve_scene(policy, case):
    if case == "trace-serve-demo":
        return ("第 10 刻领取生成权，第 12 刻回答提交成功，第 13 刻撤权，第 14 刻页面读取。",
                "提交成功能否代替第 14 刻的授权判断？")
    serve = policy.serve_answer
    if serve is None:
        raise ValueError("需要 LAB-335")
    who = Audience("北", "甲", "T7")
    draft = ("supported", (42, 71))
    expected = GenerationClaim(who, 3, 7, GenerationLease("A", 1, 15))
    events = []

    def generate(claim):
        if claim != expected:
            raise ValueError("生成前必须取得原请求范围的租约")
        events.append("生成")
        return draft

    if case in ("trace-serve-wait", "trace-serve-conflict"):
        waiting = case == "trace-serve-wait"

        def scripted_claim():
            events.append("领取")
            return "wait" if waiting else expected

        def conflict(claim, answer):
            if claim != expected or answer != draft:
                raise ValueError("草稿与领取记录不符")
            events.append("写入")
            return "conflict"

        def forbidden():
            raise ValueError("等待或冲突路径不得打开缓存")

        result = serve(scripted_claim, generate, conflict, forbidden)
        status = "pending" if waiting else "review"
        if events != (["领取"] if waiting else ["领取", "生成", "写入"]) or result != (status, None):
            raise ValueError("检查等待与冲突的短路路径")
        return (" → ".join(events), f"本轮结束 {status}，未展示草稿")

    if any(h is None for h in (policy.claim_generation, policy.fill_answer, policy.seal_generation,
                                policy.audience_answer)):
        raise ValueError("需要 LAB-331 至 LAB-335")
    revoke = case == "trace-serve-revoke"
    with inbox() as path:
        with closing(sqlite3.connect(path)) as db, db:
            create_audiences(db)
            create_payloads(db)
            create_generations(db)
            db.execute("INSERT INTO answer_grants VALUES ('北','甲','T7',3,7,1)")

        def claim():
            events.append("领取")
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                lease = policy.claim_generation(db, who, 3, 7, "A", 10 if len(events) == 1 else 14, 5)
                if not db.in_transaction:
                    raise ValueError("领取事务被提前结束")
                return GenerationClaim(who, 3, 7, lease) if isinstance(lease, GenerationLease) else lease

        def seal(token, answer):
            if token != expected or answer != draft:
                raise ValueError("不得替换生成租约或草稿")
            events.append("提交")
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA foreign_keys=ON")
                db.execute("BEGIN IMMEDIATE")
                status = policy.seal_generation(db, token, 12, answer, policy.fill_answer)
                if status != "stored" or not db.in_transaction:
                    raise ValueError("应在同一事务内完成首次写入")
            if revoke:
                with closing(sqlite3.connect(path)) as db, db:
                    db.execute("UPDATE answer_grants SET enabled=0")
                events.append("撤权")
            return status

        def read():
            events.append("复核")
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")

                def open_entry(entry):
                    if revoke:
                        raise ValueError("撤权后不得读取缓存正文")
                    events.append("打开")
                    row = db.execute("SELECT label,refs FROM answer_payloads WHERE entry=?", (entry,)).fetchone()
                    if row != (draft[0], json.dumps(draft[1])):
                        raise ValueError("未找到本次提交的回答")
                    return row[0], tuple(json.loads(row[1]))

                return policy.audience_answer(db, who, 3, 7, open_entry)

        result = serve(claim, generate, seal, read)
        with closing(sqlite3.connect(path)) as db:
            saved = db.execute("""SELECT tenant,viewer,ticket,epoch,version,label,refs FROM answer_index
                                  JOIN answer_payloads USING(entry)""").fetchall()
            if saved != [("北", "甲", "T7", 3, 7, draft[0], json.dumps(draft[1]))]:
                raise ValueError("发布记录不完整")
        if revoke:
            if events != ["领取", "生成", "提交", "撤权", "复核"] or result != ("unavailable", None):
                raise ValueError("提交后撤权时必须隐藏草稿")
            return (" → ".join(events), "未向页面交付任何回答")
        if result != ("answered", draft) or events != ["领取", "生成", "提交", "复核", "打开"]:
            raise ValueError("首次生成必须经复核后打开")
        again = serve(claim, generate, seal, read)
        if again != result or events[5:] != ["领取", "复核", "打开"]:
            raise ValueError("再次打开应命中缓存并重新授权，不得重做推理")
        return (" → ".join(events), "两次请求只生成一次，每次展示都重新复核权限")


class AnswerSignal:
    """一份请求范围内共享的进程内通知。只携带变化序号。"""

    def __init__(self):
        self._condition = Condition()
        self._revision = 0

    def revision(self):
        with self._condition:
            return self._revision

    def notify(self):
        with self._condition:
            self._revision += 1
            self._condition.notify_all()

    def wait_after(self, seen, timeout):
        with self._condition:
            return self._condition.wait_for(lambda: self._revision != seen, timeout=timeout)


def notify_scene(policy, case):
    signal = AnswerSignal()
    if case == "trace-notify-demo":
        before = signal.revision()
        signal.notify()
        after = signal.revision()
        return ("查询返回 pending。后台在查询结束和开始等待之间完成。",
                f"以查询前序号 {before} 检查变化 {signal.wait_after(before, 0)}，"
                f"以查询后序号 {after} 检查变化 {signal.wait_after(after, 0)}。")
    if policy.await_answer is None:
        raise ValueError("需要 LAB-336")
    integrated = case in ("trace-notify-revoke", "trace-notify-flow")
    if integrated and policy.serve_answer is None:
        raise ValueError("需要 LAB-335")
    revoked = case == "trace-notify-revoke"
    noise = case == "trace-notify-noise"
    pending = ("pending", None)
    answer = ("answered", ("symptom", (8,)))
    events = []
    reads = []

    def revision():
        events.append("记序号")
        return signal.revision()

    def forbidden(*args):
        raise ValueError("等待者不得重新生成或提交回答")

    def probe():
        events.append("查询")
        if events.count("查询") > 2:
            raise ValueError("检查次数超出预算")
        ready = signal.revision() > 0 and not noise

        def read():
            reads.append("复核")
            return None if revoked else answer[1]

        if integrated:
            result = policy.serve_answer(lambda: "ready" if ready else "wait", forbidden, forbidden, read)
        else:
            result = answer if ready else pending
        if not ready:
            # 旧查询已经完成，等待者尚未注册，刻意让后台线程在这个间隙发出通知。
            with ThreadPoolExecutor(max_workers=1) as executor:
                executor.submit(signal.notify).result()
        return result

    def wait_after(seen):
        events.append("等待")
        if seen != 0 or events.count("等待") != 1:
            raise ValueError("请使用查询前记录的变化序号，并检查剩余预算")
        return signal.wait_after(seen, 0)

    result = policy.await_answer(2, revision, probe, wait_after)
    expected = pending if noise else (("unavailable", None) if revoked else answer)
    if (result != expected or events != ["记序号", "查询", "等待", "记序号", "查询"]
            or reads != (["复核"] if integrated else [])):
        raise ValueError("核对通知、查询、读取顺序与最终状态")
    return (" → ".join(events), f"本轮结束 {result[0]}，等待者未触发推理")
