"""LAB-448 准备清理交付历史，哪些版本的证据仍有缺口？

表结构见 grant_store。对 grants、grant_claims、grant_acks、grant_proofs
做一次只读对账。检查四表任一出现的版本，范围为 after < revision <= ceiling。
按版本升序返回 (版本, 状态) 组成的元组，每个版本恰好一项。版本可能跳号。
同版本可有多个副本的确认。按下列优先级给出首个判断。

1. 主凭证缺失为 orphan。仅从 grants 出发会让这些残留记录逃过审计。
2. 存在任一副本名与凭证不符的确认为 mismatch，即使另有正确确认。
3. 无确认时，有来源记录为 unpaired，否则为 pending。
4. 有确认但无来源为 legacy。不得用当前领取记录猜测历史确认者。
5. 有确认和来源，但缺少领取记录，或领取者、代号任一与来源不符为 drift。
6. 其余为 verified。这里只核对历史关联，当前租约是否到期不影响结果。

仅执行一条只读 SQL，绑定非负整数边界。不得逐版本查库、枚举空号、
修改数据或接管事务。verified 仅表示证据完整，不自动授权清理。
提示　类比 Java 服务的离线对账。考虑如何用 UNION 收集版本，再判断
一对多的确认记录，避免一张凭证输出多行。NULL 比较有什么陷阱？
复盘　如果分多页审计时又有新确认到达，怎样保证整份报告来自同一时刻？
"""

import sqlite3

from .context_checkpoint import grant_store

HOOK = "audit_grant_evidence"


def solve(db: sqlite3.Connection, after: int, ceiling: int) -> tuple[tuple[int, str], ...]:
    raise NotImplementedError("TODO LAB-448")


def check():
    with grant_store() as (db, reader):
        assert solve(reader, 0, 1) == ()
        end = 10**15
        with db:
            db.executemany("INSERT INTO grants VALUES (?, 'B')",
                           [(i,) for i in (4, 5, 6, 7, 8, 9, 10, 11, end)])
            db.executemany("INSERT INTO grant_acks VALUES (?, 'B')",
                           [(i,) for i in (1, 4, 7, 8, 9, 10, 11)])
            db.executemany("INSERT INTO grant_acks VALUES (?, 'X')", [(4,), (end,)])
            db.executemany("INSERT INTO grant_claims VALUES (?, 'w', 2, 5)",
                           [(i,) for i in (2, 4, 5, 7, 9, 10, 11)])
            db.executemany("INSERT INTO grant_proofs VALUES (?, ?, ?, 'r')",
                           [(3, "w", 2), (4, "w", 2), (6, "w", 2), (8, "w", 2),
                            (9, "x", 2), (10, "w", 1), (11, "w", 2)])
        reader.execute("PRAGMA query_only=ON")
        reader.execute("BEGIN")
        statements = []
        reader.set_trace_callback(statements.append)
        try:
            rows = solve(reader, 0, end)
        finally:
            reader.set_trace_callback(None)
        assert len(statements) == 1 and reader.in_transaction
        assert rows == ((1, "orphan"), (2, "orphan"), (3, "orphan"), (4, "mismatch"),
                        (5, "pending"), (6, "unpaired"), (7, "legacy"), (8, "drift"),
                        (9, "drift"), (10, "drift"), (11, "verified"), (end, "mismatch"))
        assert solve(reader, 4, 7) == rows[4:7]
        assert solve(reader, 11, 11) == ()
        assert solve(reader, end, 1) == ()
        reader.rollback()
