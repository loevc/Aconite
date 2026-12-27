"""LAB-103 · 用 SQLite 按复合游标读取一页日志。

表结构见 logtool.database。表只追加，seq 是递增的入库序号，minute 是事件时间。
用一条参数化 SELECT 返回 Log 元组。限制为 scope.service、[start,end) 和
seq <= watermark。按 minute 降序，同分钟按 seq 降序。cursor 是上一页最后
一行的 (minute, seq)，只取严格排在它后面的行。None 从首页开始。
在 SQL 内限制为 scope.limit 条，不用 OFFSET。不要修改或关闭连接。
提示　类比 JDBC 键集分页。想一想同一分钟有三条记录却只允许每次读两条时会怎样。
复盘　若旧记录也允许原地修改，仅固定最大入库序号还能保证一致读取吗？
"""

from contextlib import closing
import sqlite3

from .logtool import Log, Scope, database

HOOK = "scanlogs"


def solve(db: sqlite3.Connection, scope: Scope, watermark: int,
          cursor: tuple[int, int] | None) -> tuple[Log, ...]:
    raise NotImplementedError("TODO LAB-103")


def check():
    rows = (Log(1, "a", 3, "x"), Log(2, "a", 5, "y"), Log(3, "a", 5, "z"),
            Log(4, "b", 5, "q"), Log(5, "a", 6, "r"), Log(6, "a", 4, "s"))
    scope = Scope("a", 3, 6, 2)
    with closing(database(rows)) as db:
        sql = []
        db.set_trace_callback(sql.append)
        assert solve(db, scope, 5, None) == (rows[2], rows[1])
        db.set_trace_callback(None)
        assert len(sql) == 1 and "LIMIT" in sql[0].upper() and "OFFSET" not in sql[0].upper()
        assert solve(db, scope, 5, (5, 3)) == (rows[1], rows[0]), "同分钟续读"
        assert solve(db, scope, 5, (5, 2)) == (rows[0],), "迟到记录不能混入"
        assert solve(db, scope, 6, (5, 2)) == (rows[5], rows[0])
        assert solve(db, scope, 6, (3, 1)) == ()
        assert solve(db, Scope("b", 5, 6, 1), 6, None) == (rows[3],)
        assert db.total_changes == len(rows)
