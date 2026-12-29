"""LAB-333 共享回答生成权，避免多个窗口同时触发相同推理。

调用方已在 SQLite 开启 BEGIN IMMEDIATE。who、epoch、version、worker 可信，
now 是非负整数，ttl 是正整数，均排除 bool，非法时先抛 ValueError。
表结构见 answer_delivery 的 create_audiences、create_payloads、create_generations。

按以下顺序处理。范围键为租户、读者、工单、授权代次和证据版本五项。
1. 当前授权未启用、缺失或与范围不符，返回 stale。不得先暴露缓存状态。
2. 目标 answer_index 已存在，关联正文存在返回 ready，正文缺失返回 review。
   这里只检查是否有内容，不能直接展示，后续读取另行校验。
3. 已有租约且 now < expires 返回 wait，即使 worker 同名。以上路径均不写入。
4. 否则新建或更新该范围的一行租约。首次 generation=1，到期接管将原代次
   加一，expires=now+ttl。返回对应 GenerationLease，其他范围保持不变。

仅使用参数化 SQL，不提交、回滚、等待或调用模型。数据库异常原样传播。
提示：对比 Go singleflight 与多个数据库连接的竞争。不要把授权代次当租约代次。
复盘：若旧执行者在接管后才完成生成，单靠领取阶段的互斥能防止迟到写入吗？
"""

import sqlite3
from contextlib import closing
from dataclasses import astuple, replace

from .answer_delivery import Audience, GenerationLease, create_audiences, create_generations, create_payloads

HOOK = "claim_generation"


def solve(db: sqlite3.Connection, who: Audience, epoch: int, version: int,
          worker: str, now: int, ttl: int) -> GenerationLease | str:
    raise NotImplementedError("TODO LAB-333")


def check():
    who = Audience("a:b", "u'1", "X")
    with closing(sqlite3.connect(":memory:")) as db:
        for create in (create_audiences, create_payloads, create_generations):
            create(db)
        db.execute("INSERT INTO answer_grants VALUES (?,?,?,8,9,1)", astuple(who))
        old = (*astuple(who), 7, 9, "A", 11, 99)
        db.execute("INSERT INTO answer_generations VALUES (?,?,?,?,?,?,?,?)", old)
        db.execute("INSERT INTO answer_index VALUES (17,?,?,?,8,6)", astuple(who))
        db.commit()
        db.execute("BEGIN IMMEDIATE")

        def expect(result, worker="A", now=10, user=who, epoch=8, version=9):
            before = db.total_changes
            assert solve(db, user, epoch, version, worker, now, 4) == result
            assert db.in_transaction and db.total_changes == before + int(isinstance(result, GenerationLease))

        for now, ttl in ((True, 4), (-1, 4), (1.5, 4), (1, False), (1, 0), (1, 3.5)):
            try:
                solve(db, who, 8, 9, "A", now, ttl)
            except ValueError:
                continue
            raise AssertionError("非法时刻或租期")
        expect("stale", user=replace(who, tenant="other"))
        expect("stale", epoch=7)
        expect("stale", version=6)
        expect(GenerationLease("A", 1, 14))
        expect("wait", now=13)
        expect("wait", worker="B", now=13)
        expect(GenerationLease("B", 2, 18), worker="B", now=14)
        db.execute("INSERT INTO answer_index VALUES (19,?,?,?,8,9)", astuple(who))
        expect("review", now=15)
        db.execute("INSERT INTO answer_payloads VALUES (19,'symptom','[8]')")
        expect("ready", now=20)
        db.execute("UPDATE answer_grants SET enabled=0")
        expect("stale", now=20)
        assert set(db.execute("SELECT * FROM answer_generations")) == {old, (*astuple(who), 8, 9, "B", 2, 18)}
