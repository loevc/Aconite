"""LAB-445 发放凭证后进程退出，怎样分批找回尚未确认的交付？

SQLite 表 grants(revision, replica) 保存不可变凭证，正整数版本唯一且递增，
允许跳号。grant_acks(revision, replica) 只追加确认。版本和副本名都相同
才算交付成功，错配确认不能遮住凭证。两表结构见 grant_store。

调用方在每轮开始时固定 ceiling。只读查询 after < revision <= ceiling
范围内、本页查询时尚未确认的凭证，按版本升序返回最多 limit 项。
返回 (凭证元组, 续页游标或 None)，每项为 (revision, replica)。
仅当还有更多符合条件的行时，游标为本页最后返回的版本。即使刚好满页，
没有更多也要返回 None。after 和 ceiling 非负，limit 在 1 到 1000 之间。

每次只执行一条参数化 SELECT，最多从 SQLite 读回 limit + 1 行。
不得修改数据、管理事务、关闭连接或发送凭证。新一轮从 after=0 重扫，
因为读到不代表已交付。页间可能新增确认，按行数跳过会漏掉待投凭证。

提示　类比 Java 后端的游标分页。考虑如何在 SQL 中排除已确认的行，
再判断是否还有下一页。复盘　若两名投递者同时读到同一凭证，怎样避免
重复领取？为什么仅设置扫描上界还不够？
"""

import sqlite3

from .context_checkpoint import grant_store

HOOK = "scan_pending_grants"
Grant = tuple[int, str]


def solve(db: sqlite3.Connection, after: int, ceiling: int,
          limit: int) -> tuple[tuple[Grant, ...], int | None]:
    raise NotImplementedError("TODO LAB-445")


def check():
    with grant_store() as (writer, reader):
        assert solve(reader, 0, 0, 1) == ((), None)
        end = 10**15
        rows = ((8, "A"), (10, "B"), (11, "O'Brien"), (17, "A"), (end, "C"))
        with writer:
            writer.executemany("INSERT INTO grants VALUES (?, ?)", rows)
            writer.executemany("INSERT INTO grant_acks VALUES (?, ?)", ((10, "B"), (11, "B")))
        reader.execute("PRAGMA query_only=ON")
        statements = []
        reader.set_trace_callback(statements.append)
        try:
            page, cursor = solve(reader, 0, 17, 2)
        finally:
            reader.set_trace_callback(None)
        assert (page, cursor) == (((8, "A"), (11, "O'Brien")), 11)
        assert len(statements) == 1 and not reader.in_transaction
        with writer:
            writer.execute("INSERT INTO grant_acks VALUES (8, 'A')")
        assert solve(reader, cursor, 17, 1) == (((17, "A"),), None)
        assert solve(reader, 0, 17, 2) == (((11, "O'Brien"), (17, "A")), None)
        assert solve(reader, 17, end, 1) == (((end, "C"),), None)
        assert solve(reader, 17, 11, 1) == ((), None)
        reader.execute("BEGIN")
        assert solve(reader, 0, end, 1) == (((11, "O'Brien"),), 11)
        assert reader.in_transaction
        reader.rollback()
