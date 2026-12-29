"""流式用量账本练习。两个账户有同名请求，甲还有另一笔未结束的预留。"""

import sqlite3
from contextlib import closing
from dataclasses import dataclass

from .page_inbox import inbox
from .token_stream import StreamUsage, UsageRecord, UsageUpdate

OWNER = "甲'组"
ESTIMATE = UsageRecord("gen-7", StreamUsage(30, 10, 0), False)
FINAL = UsageRecord("gen-7", StreamUsage(35, 0, 5), True)


def prepare_ledger(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE wallets(
            owner TEXT PRIMARY KEY, available INTEGER NOT NULL, held INTEGER NOT NULL CHECK(held>=0),
            spent INTEGER NOT NULL)""")
        db.execute("""CREATE TABLE stream_usage(
            owner TEXT NOT NULL, request TEXT NOT NULL, charged INTEGER NOT NULL,
            held INTEGER NOT NULL, released INTEGER NOT NULL, final INTEGER NOT NULL CHECK(final IN (0,1)),
            PRIMARY KEY(owner, request))""")
        db.executemany("INSERT INTO wallets VALUES (?,?,?,?)", [(OWNER, 50, 20, 30), ("乙", 60, 40, 0)])
        db.executemany("INSERT INTO stream_usage VALUES (?,?,?,?,?,?)",
                       [(OWNER, "gen-7", 30, 10, 0, 0), (OWNER, "gen-8", 0, 10, 0, 0),
                        ("乙", "gen-7", 0, 40, 0, 0)])


def ledger_rows(path):
    with closing(sqlite3.connect(path)) as db:
        return (db.execute("SELECT * FROM wallets ORDER BY rowid").fetchall(),
                db.execute("SELECT * FROM stream_usage ORDER BY rowid").fetchall())


def post_once(path, post, owner, incoming, reconcile, *, interrupt=False):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if interrupt:
            db.execute("""CREATE TEMP TRIGGER fail_usage BEFORE UPDATE ON stream_usage
                WHEN (SELECT spent FROM wallets WHERE owner=NEW.owner)=35
                BEGIN SELECT RAISE(ABORT, 'usage interrupted'); END""")
        result = post(db, owner, incoming, reconcile)
        if not db.in_transaction:
            raise ValueError("事务应由外层提交")
        return result, db.total_changes


@dataclass(frozen=True)
class BalanceIssue:
    owner: str
    kind: str
    request: str | None
    delta: int


def inspect_ledger(path, audit):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        statements = []
        db.set_trace_callback(statements.append)
        try:
            result = audit(db)
        finally:
            db.set_trace_callback(None)
        if not db.in_transaction or not 1 <= len(statements) <= 2:
            raise ValueError("对账必须保留读事务，执行一到两条查询")
        return result


def balance_scene(policy, case):
    if case == "trace-balance-demo":
        return ("甲多记 5 点冻结额，乙少记 5 点。两边请求明细没有变化。",
                "只核对全库总额会看到什么？能据此决定给哪个账户退款吗？")
    if policy.audit_usage is None:
        raise ValueError("需要 LAB-358")
    with inbox() as path:
        prepare_ledger(path)
        if case == "trace-balance-flow":
            if policy.post_usage is None:
                raise ValueError("需要 LAB-357")
            if inspect_ledger(path, policy.audit_usage) != ():
                raise ValueError("初始账目应一致")
            change = UsageUpdate(FINAL, 5, 5)
            if post_once(path, policy.post_usage, OWNER, FINAL, lambda *_: change) != ("applied", 2):
                raise ValueError("检查最终回执入账")
            if inspect_ledger(path, policy.audit_usage) != ():
                raise ValueError("释放额已返回可用余额，不能再计入冻结额")
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE wallets SET spent=30 WHERE owner=?", (OWNER,))
            expected = (BalanceIssue(OWNER, "spent", None, -5),)
        elif case == "trace-balance-offset":
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE wallets SET held=held+5 WHERE owner=?", (OWNER,))
                db.execute("UPDATE wallets SET held=held-5 WHERE owner='乙'")
            expected = (BalanceIssue("乙", "held", None, -5), BalanceIssue(OWNER, "held", None, 5))
        else:
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("DELETE FROM wallets WHERE owner='乙'")
                db.execute("UPDATE stream_usage SET final=1 WHERE request='gen-7'")
            expected = (BalanceIssue("乙", "orphan", "gen-7", 0),
                        BalanceIssue("乙", "final_hold", "gen-7", 40),
                        BalanceIssue(OWNER, "final_hold", "gen-7", 10))
        if inspect_ledger(path, policy.audit_usage) != expected:
            raise ValueError("核对差额方向、孤立请求和终态残留冻结额")
        return tuple(f"{i.owner} / {i.request or '账户'} / {i.kind} / {i.delta:+d}" for i in expected)


def post_scene(policy, case):
    if case == "trace-post-demo":
        return ("甲共冻结 20 点，其中 gen-7 和 gen-8 各占 10 点。乙也有一条 gen-7。",
                "甲的 gen-7 本次补计 5 点、释放 5 点。若第二次写入失败，哪些记录必须回滚？")
    if policy.post_usage is None:
        raise ValueError("需要 LAB-357")
    flow = case == "trace-post-flow"
    if flow and policy.reconcile_usage is None:
        raise ValueError("需要 LAB-356")
    calls = []

    def reconcile(current, incoming):
        calls.append((current, incoming))
        if flow:
            return policy.reconcile_usage(current, incoming)
        if current == ESTIMATE:
            return UsageUpdate(FINAL, 5, 5)
        return UsageUpdate(FINAL, 0, 0)

    with inbox() as path:
        prepare_ledger(path)
        before = ledger_rows(path)
        if case == "trace-post-rollback":
            try:
                post_once(path, policy.post_usage, OWNER, FINAL, reconcile, interrupt=True)
            except sqlite3.IntegrityError as exc:
                if str(exc) != "usage interrupted":
                    raise
                if ledger_rows(path) != before or calls != [(ESTIMATE, FINAL)]:
                    raise ValueError("账户和用量记录必须一起回滚")
                return ("账户更新后触发故障。新连接读到原账户余额和原用量。",)
            raise ValueError("用量写入失败应向上层传播")
        for incoming, expected in ((FINAL, ("applied", 2)), (FINAL, ("unchanged", 0)),
                                   (ESTIMATE, ("unchanged", 0))):
            if post_once(path, policy.post_usage, OWNER, incoming, reconcile) != expected:
                raise ValueError("核对首次写入和重复、迟到消息的写入行数")
        wallets, usage = before
        wallets[0] = (OWNER, 55, 10, 35)
        usage[0] = (OWNER, "gen-7", 35, 0, 5, 1)
        if ledger_rows(path) != (wallets, usage) or calls != [(ESTIMATE, FINAL), (FINAL, FINAL), (FINAL, ESTIMATE)]:
            raise ValueError("检查账户隔离、同账户其他预留及重读状态")
        return ("甲可用 55 点、冻结 10 点、已计 35 点。乙和甲的另一条请求保持不变。",)
