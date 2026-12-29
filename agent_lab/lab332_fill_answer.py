"""LAB-332 两名执行者同时生成回答，谁能填充读者的缓存？

调用方在生成结束后开启 BEGIN IMMEDIATE，who、epoch、version 和 verdict 是可信的
生成时快照，查看 answer_delivery 的 create_audiences 和 create_payloads。

1. 在当前写事务中核对 answer_grants。租户、读者、工单、授权代次和证据版本
   必须全部匹配且 enabled=1，否则返回 stale。即使存在旧缓存也要先检查授权。
2. 用相同五个字段定位 answer_index。索引已存在时，读取关联 answer_payloads。
   label 与 refs 都完全相同返回 duplicate，内容缺失或不同返回 conflict。
   refs 一律按 json.dumps(verdict[1]) 的默认格式存储与比较，引用顺序有意义。
3. 没有索引时，插入一行索引，让 SQLite 分配 entry，再用该 entry 插入一行内容，
   返回 stored。其他路径不得写入，禁止覆盖、修补、改动其他读者的缓存。

使用参数化 SQL。禁止自行提交、回滚或关闭连接，异常原样传播，外层负责回滚。
提示：对比 JDBC getGeneratedKeys 与 SELECT MAX(entry) 的语义。检查本次插入的游标。
复盘：同一键出现不同内容时，为什么不应该简单地让最后一次写入获胜？
"""

import json
import sqlite3
from contextlib import closing
from dataclasses import astuple, replace

from .answer_delivery import Audience, Verdict, create_audiences, create_payloads

HOOK = "fill_answer"


def solve(db: sqlite3.Connection, who: Audience, epoch: int, version: int, verdict: Verdict) -> str:
    raise NotImplementedError("TODO LAB-332")


def check():
    who = Audience("org:a", "u'7", "case:8")
    value = ("supported", (71, 42))
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA foreign_keys=ON")
        create_audiences(db)
        create_payloads(db)
        db.execute("INSERT INTO answer_index VALUES (102,'other',?,?,5,9)", (who.viewer, who.ticket))
        db.execute("INSERT INTO answer_grants VALUES (?,?,?,5,9,1)", astuple(who))
        db.commit()
        db.execute("BEGIN IMMEDIATE")

        def expect(status, user=who, epoch=5, version=9, draft=value):
            before = db.total_changes
            assert solve(db, user, epoch, version, draft) == status
            assert db.in_transaction and db.total_changes - before == (2 if status == "stored" else 0)

        for user in (replace(who, tenant="other"), replace(who, viewer="U'7"), replace(who, ticket="case:9")):
            expect("stale", user)
        expect("stale", epoch=4)
        expect("stale", version=8)
        expect("stored")
        expect("duplicate")
        expect("conflict", draft=("supported", (42, 71)))
        expect("conflict", draft=("conflict", (71, 42)))
        rows = list(db.execute("SELECT * FROM answer_index WHERE entry != 102"))
        assert len(rows) == 1 and rows[0][1:] == (*astuple(who), 5, 9)
        assert list(db.execute("SELECT * FROM answer_payloads")) == [(rows[0][0], value[0], json.dumps(value[1]))]
        db.execute("UPDATE answer_grants SET enabled=0")
        expect("stale")
        db.execute("UPDATE answer_grants SET enabled=1, epoch=6")
        expect("stale")
        expect("stored", epoch=6)
        db.execute("DELETE FROM answer_payloads")
        expect("conflict", epoch=6)
