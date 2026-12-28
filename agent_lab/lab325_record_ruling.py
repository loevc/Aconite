"""LAB-325 两名审核人给出不同决定，重试与改判如何区分？

调用方已认证审核人并开启 BEGIN IMMEDIATE。Ruling 含审核时看到的合法登记和两份
不同回执，fields() 顺序对应 reply_rulings。表与触发器见 reply_staging.py。

1. reviewer 和 reason 必须为非空白字符串，choice 只能是 first 或 rival。
   否则返回 invalid。原文参与比较，不做裁剪或规范化。
2. 按 (run_id, seq) 查已有决定。全部字段相同返回 duplicate，任一字段不同
   返回 locked。优先于当前证据核对，保证页面超时后重放能找回已记录的决定。
3. 没有决定时，intents 必须匹配 ticket 全部字段。staged_replies 和 reply_conflicts
   必须按原顺序匹配 ticket 加对应 ended、kind。目标序号不能已有 receipts 或
   settlements。任一条件不满足返回 stale，不能用旧页面替新证据作决定。
4. 仅在通过时追加一条完整决定，返回 recorded。其余路径只读。使用参数化 SQL，
   不改动证据、不解除结算限制、不管理事务，数据库异常原样传播。

提示：类比 Java 审核接口，区分请求幂等与乐观并发控制。审核人由可信调用方提供。
复盘：为什么仅比较 choice 不能判断第二次请求是不是同一次提交？
"""

import sqlite3
from contextlib import closing
from dataclasses import astuple, replace

from .evidence_journal import PROBE_INTENT, create_intents, create_journal
from .reply_staging import Ruling, create_conflicts, create_rulings
from .restart_fixture import create_staged
from .wake_workers import create_receipts

HOOK = "record_ruling"


def solve(db: sqlite3.Connection, request: Ruling) -> str:
    raise NotImplementedError("TODO LAB-325")


def check():
    t = replace(PROBE_INTENT, run_id="case'9", seq=5)
    request = Ruling(t, 31, "pass", 33, "drop", "甲", "rival", "  核对 'B' 记录  ")
    with closing(sqlite3.connect(":memory:")) as db:
        for create in (create_journal, create_intents, create_staged, create_receipts, create_conflicts, create_rulings):
            create(db)
        db.execute("INSERT INTO intents VALUES (?,?,?,?,?,?)", astuple(t))
        db.execute("INSERT INTO staged_replies VALUES (?,?,?,?,?,?,?,?)", (*astuple(t), 31, "pass"))
        db.execute("INSERT INTO reply_conflicts VALUES (?,?,?,?,?,?,?,?)", (*astuple(t), 33, "drop"))
        db.execute("INSERT INTO settlements VALUES (?,?,?,?,?,?,?)", (t.run_id, 4, t.tool, 1, 19, "ok", "rule"))
        db.commit()
        db.execute("BEGIN IMMEDIATE")

        def expect(status, **changes):
            before = db.total_changes
            assert solve(db, replace(request, **changes)) == status, (status, changes)
            assert db.in_transaction and db.total_changes == before + int(status == "recorded")

        expect("invalid", choice="both")
        expect("invalid", reviewer="  ")
        expect("invalid", reason=None)
        expect("stale", first_ended=32)
        expect("stale", rival_kind="rule")
        expect("stale", ticket=replace(t, cost=99))
        db.execute("SAVEPOINT clean")
        for sql in ("DELETE FROM intents", "UPDATE intents SET token='new'", "DELETE FROM staged_replies",
                    "UPDATE reply_conflicts SET cost=99", "DELETE FROM reply_conflicts"):
            db.execute(sql)
            expect("stale")
            db.execute("ROLLBACK TO clean")
        db.execute("INSERT INTO receipts VALUES (?,?,?,?,?,?,?,?)", (*astuple(t), 31, "pass"))
        expect("stale")
        db.execute("ROLLBACK TO clean")
        expect("recorded")
        db.execute("DELETE FROM intents")
        expect("duplicate")
        expect("invalid", reason=" ")
        expect("locked", reviewer="乙")
        expect("locked", reason=request.reason.strip())
        expect("locked", choice="first")
        expect("locked", first_ended=30)
        assert list(db.execute("SELECT * FROM reply_rulings")) == [request.fields()]
