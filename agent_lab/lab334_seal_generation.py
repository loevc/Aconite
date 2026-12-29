"""LAB-334 旧生成者迟到时，怎样让缓存写入和生成权结束一起生效？

调用方已开启 BEGIN IMMEDIATE。claim 由运行时将 LAB-333 租约绑定到原请求范围，
verdict 已校验。先检查 now 为非负整数（排除 bool），否则抛 ValueError。

1. 当前 answer_grants 的租户、读者、工单、授权代次、版本必须匹配且 enabled=1。
   不满足返回 stale，优先于租约判断。
2. 同一五字段范围的 answer_generations 必须与 claim.lease 的 worker、generation、
   expires 全匹配，并且 now < expires。否则返回 fenced。以上拒绝路径均只读。
3. 通过后在原连接上调用一次 fill(db, who, epoch, version, verdict)，参数来自原请求。
   若返回 stored 或 duplicate，仅将本行 expires 设为 now，保留 worker 和 generation。
   其他状态不修改租约。原样返回回调状态。回调前不能提前修改任何数据。

仅用参数化 SQL。不提交、不回滚、不重发模型请求，异常原样传播，外层事务负责回滚。
提示：类比 Java 服务的版本检查。读者授权与后台租约分别防止哪一类过期写入？
复盘：若直接删除租约，缓存后续失效时从第 1 代重新计数，会带来什么风险？
"""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import astuple, replace
from unittest.mock import Mock

from .answer_delivery import Audience, GenerationClaim, GenerationLease, Verdict, create_audiences, create_generations

HOOK = "seal_generation"


def solve(db: sqlite3.Connection, claim: GenerationClaim, now: int, verdict: Verdict,
          fill: Callable[[sqlite3.Connection, Audience, int, int, Verdict], str]) -> str:
    raise NotImplementedError("TODO LAB-334")


def check():
    who = Audience("north", "o'neil", "T7")
    lease = GenerationLease("worker", 9, 30)
    claim = GenerationClaim(who, 4, 7, lease)
    draft = ("supported", (42, 71))
    forbidden = Mock(side_effect=AssertionError("不应触发缓存写入"))
    with closing(sqlite3.connect(":memory:")) as db:
        create_audiences(db)
        create_generations(db)
        db.execute("INSERT INTO answer_grants VALUES (?,?,?,4,7,1)", astuple(who))
        row = (*astuple(who), 4, 7, *astuple(lease))
        other = (*astuple(who), 4, 6, *astuple(lease))
        db.executemany("INSERT INTO answer_generations VALUES (?,?,?,?,?,?,?,?)", [row, other])
        db.commit()
        db.execute("BEGIN IMMEDIATE")
        before = db.total_changes
        for now in (-1, True, 2.5):
            try:
                solve(db, claim, now, draft, forbidden)
            except ValueError:
                continue
            raise AssertionError("非法时间")
        for altered in (replace(claim, epoch=3), replace(claim, version=6),
                        replace(claim, who=replace(who, tenant="south"))):
            assert solve(db, altered, 31, draft, forbidden) == "stale"
        for wrong in (replace(lease, worker="B"), replace(lease, generation=8), replace(lease, expires=31)):
            assert solve(db, replace(claim, lease=wrong), 29, draft, forbidden) == "fenced"
        assert solve(db, claim, 30, draft, forbidden) == "fenced"
        assert db.total_changes == before
        db.execute("SAVEPOINT original")
        for status in ("stored", "duplicate", "conflict", "stale"):
            fill = Mock(return_value=status)
            assert solve(db, claim, 29, draft, fill) == status
            fill.assert_called_once_with(db, who, 4, 7, draft)
            expected = (*row[:-1], 29) if status in ("stored", "duplicate") else row
            assert set(db.execute("SELECT * FROM answer_generations")) == {other, expected}
            assert db.in_transaction
            db.execute("ROLLBACK TO original")
        fault = OSError("缓存写入中断")
        try:
            solve(db, claim, 29, draft, Mock(side_effect=fault))
        except OSError as exc:
            assert exc is fault
        else:
            raise AssertionError("回调异常不能被吞掉")
        assert set(db.execute("SELECT * FROM answer_generations")) == {other, row}
        db.execute("UPDATE answer_grants SET enabled=0")
        assert solve(db, claim, 29, draft, forbidden) == "stale"
