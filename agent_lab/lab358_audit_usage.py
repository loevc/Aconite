"""LAB-358 全库总点数没变，为什么仍有账户对不上？

在调用方已开启的内部只读快照中，使用一到两条查询核对全部账户。表结构见
usage_ledger.prepare_ledger。假设全部历史请求均保留，账户只用于本教学模型，
金额均为非负整数，账户名、请求号有效。返回 BalanceIssue 组成的 tuple。

每个现存账户分别核对 held 与其请求 held 之和、spent 与请求 charged 之和。
没有请求时按零计算。差额为账户值减明细合计，仅非零时各报一条，kind 为
"held" 或 "spent"，request=None。计算时包含终态请求。没有初始充值凭据，
不要推算 available，也不要把历史 released 再加到 held 或 spent。

每个缺少账户的请求报告 "orphan"，delta=0，不能虚构账户差额。所有 final=1
且 held>0 的请求另报 "final_hold"，delta 为该请求冻结额。两种问题可共存，
均填原请求号。按 owner 字典序、类型顺序 held → spent → orphan → final_hold、
同类型内按请求号字典序排列。不得结束事务、修改数据或吞掉数据库异常。

提示：类比 Java 批量对账，注意空集合和连接方向。复盘：一项差额能否证明
出错的是账户、明细还是两者？为什么只读 Agent 应把定位和修复分开？
"""

import sqlite3
from contextlib import closing

from .page_inbox import inbox
from .usage_ledger import OWNER, BalanceIssue, inspect_ledger, ledger_rows, prepare_ledger

HOOK = "audit_usage"


def solve(db: sqlite3.Connection) -> tuple[BalanceIssue, ...]:
    raise NotImplementedError("TODO LAB-358")


def check():
    with inbox() as path:
        prepare_ledger(path)
        assert inspect_ledger(path, solve) == ()
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("UPDATE wallets SET available=1, held=18, spent=32 WHERE owner=?", (OWNER,))
            db.execute("INSERT INTO wallets VALUES ('A', 5, 3, 9)")
            db.execute("INSERT INTO wallets VALUES ('Z', 1, 0, 0)")
            db.execute("UPDATE stream_usage SET final=1 WHERE owner=?", (OWNER,))
            db.execute("DELETE FROM wallets WHERE owner='乙'")
            db.executemany("INSERT INTO stream_usage VALUES ('乙',?,0,?,0,1)",
                           [("z", 0), ("a", 3)])
        before = ledger_rows(path)
        assert inspect_ledger(path, solve) == (
            BalanceIssue("A", "held", None, 3), BalanceIssue("A", "spent", None, 9),
            BalanceIssue("乙", "orphan", "a", 0), BalanceIssue("乙", "orphan", "gen-7", 0),
            BalanceIssue("乙", "orphan", "z", 0), BalanceIssue("乙", "final_hold", "a", 3),
            BalanceIssue(OWNER, "held", None, -2), BalanceIssue(OWNER, "spent", None, 2),
            BalanceIssue(OWNER, "final_hold", "gen-7", 10), BalanceIssue(OWNER, "final_hold", "gen-8", 10))
        assert ledger_rows(path) == before
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("DELETE FROM stream_usage")
            db.execute("DELETE FROM wallets")
        assert inspect_ledger(path, solve) == ()
