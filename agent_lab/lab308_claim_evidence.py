"""LAB-308 工具调用前先登记，重启后谁还能发送请求？

调用方已开启 BEGIN IMMEDIATE。表结构见 evidence_journal.create_journal 和
create_intents。每次运行串行执行，最多一条在途登记。Intent.seq 是拟写入的下一条
结算序号，token 是运行内唯一的调用编号，重投沿用原编号。cost 只预留一次调用费用。
输入、历史日志和现有登记合法，调用方已核验工具权限和额度。按以下优先级处理：

1. 仅查询本次 run_id。若已有登记，token 不同返回 busy；同 token 且六字段完全
   相同返回 pending，同 token 改过任一其他字段返回 conflict。不能覆盖或重新发起。
2. 无登记时，若最后一条结算状态为 conflict，返回 closed。否则若 seq 不等于
   已结算条数加一，或该工具已结算过，返回 stale。空日志从 1 开始。
3. 其余情况插入完整登记并返回 claimed。只有这个返回值允许调用方在事务成功提交后
   启动工具。其他结果不得写入。使用参数化 SQL，异常原样传播，不更改结算表、
   不结束事务、不执行工具。

提示：类比 Java 服务在写事务中检查幂等键和版本号。调用身份由 run_id 与 token 共同确定。
复盘：为什么 pending 不能被当成一次新的 claimed？如果原执行者还活着会怎样？
"""

import sqlite3
from contextlib import closing
from dataclasses import astuple, replace

from .evidence_journal import Intent, create_intents, create_journal, intents, record

HOOK = "claim_evidence"


def solve(db: sqlite3.Connection, intent: Intent) -> str:
    raise NotImplementedError("TODO LAB-308")


def check():
    item = Intent("run'1", 1, "token'1", "tool'1", 3, 10)
    with closing(sqlite3.connect(":memory:")) as db:
        create_journal(db)
        create_intents(db)
        with db:
            record(db, "closed", 1, "x", 1, 9, "conflict")
            record(db, "other", 1, item.tool, 1, 9, "withdrawn")
        db.execute("BEGIN IMMEDIATE")
        assert solve(db, replace(item, run_id="closed")) == "closed"
        assert solve(db, replace(item, seq=2)) == "stale"
        assert solve(db, replace(item, run_id="other", seq=2)) == "stale"
        assert not intents(db)
        assert solve(db, item) == "claimed"
        assert solve(db, item) == "pending"
        assert solve(db, replace(item, token="different", seq=9)) == "busy"
        for change in (dict(seq=2), dict(cost=4), dict(tool="other"), dict(opened=11)):
            assert solve(db, replace(item, **change)) == "conflict"
        assert intents(db) == (astuple(item),)
        other = replace(item, run_id="other", seq=2, tool="y")
        assert solve(db, other) == "claimed"
        assert intents(db) == (astuple(other), astuple(item))
        assert db.in_transaction
        db.rollback()
        assert not intents(db)
        assert db.execute("SELECT count(*) FROM settlements").fetchone() == (2,)
