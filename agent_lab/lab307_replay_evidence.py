"""LAB-307 重启后，一条网关结算记录要扣几次费用？

db 是调用方开启的只读事务，表结构见 evidence_journal.create_journal。初始参数均合法，
options 是运行开始时固定的工具目录，名字唯一，单价为正整数。仅用参数化 SQL 读取
指定 run_id，按 seq 从 1 连续回放。每条记录代表一项已结束的工具，包括内部所有重试。

返回 ResumeState。findings 在初始证据后按顺序追加成功回执。attempted 按结算顺序
每个工具记一次。available 为原目录去掉已尝试项，未尝试项全部保留原顺序。
每项扣 tries × 目录单价，now 取最后的 ended。无记录保持初始状态，review 为 False。

以下任一异常抛 ValueError，不能返回部分进度：
* seq、tries、ended 在 SQLite 读出后不是整数，序号不连续，tries 非正，
  ended 未严格递增（含相对 start），或余额透支。
* 未知工具、重复工具、无授权、非只读、目标 trace 不符或目标 kind 不属于 drop、rule。
* ok 必须携带 drop、rule、pass、timeout 之一。用目标的 trace、origin 和实际 kind
  构造 Finding。withdrawn、exhausted、budget、deadline、conflict 必须携带 SQL NULL，
  均不追加证据。其他状态非法。conflict 令 review 为 True，此后不得再有记录。

不执行工具、不重算归因、不结束事务，数据库异常原样传播。
提示：类比 Java 事件回放。运行编号用于隔离日志，请求编号用于判断证据归属。
复盘：若外部调用已经发出，结算却没提交，仅凭这张表能证明调用没有发生吗？
"""

import sqlite3
from contextlib import closing
from dataclasses import replace

from .evidence_journal import ResumeState, create_journal, record
from .report_verdict import MIRROR, OPTIONS, PROBE, TIMEOUT, Check, Finding

HOOK = "replay_evidence"


def solve(db: sqlite3.Connection, run_id: str, trace: str, findings: tuple[Finding, ...],
          options: tuple[Check, ...], budget: int, start: int) -> ResumeState:
    raise NotImplementedError("TODO LAB-307")


def check():
    key = "r'7"
    initial = (TIMEOUT.finding,)
    first = (1, PROBE.name, 2, 21, "ok", "pass")
    second = (2, MIRROR.name, 1, 26, "withdrawn", None)

    def replay(*rows):
        with closing(sqlite3.connect(":memory:")) as db:
            with db:
                create_journal(db)
                record(db, "other", 2, "unknown", 0, 0, "bad")
                for row in rows:
                    record(db, key, *row)
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            try:
                return solve(db, key, "t7", initial, OPTIONS, 5, 10)
            finally:
                assert db.in_transaction

    assert replay() == ResumeState(initial, OPTIONS, (), 5, 10)
    expected = ResumeState((*initial, replace(PROBE.target, kind="pass")),
                           tuple(c for c in OPTIONS if c not in (PROBE, MIRROR)),
                           (PROBE.name, MIRROR.name), 0, 26)
    assert replay(second, first) == expected
    for status in ("budget", "deadline", "exhausted", "conflict"):
        assert replay(first, (*second[:4], status, None)) == replace(expected, review=status == "conflict")
    for rows in ((second,), (first, (2, PROBE.name, 1, 26, "ok", "drop")),
                 ((1, MIRROR.name, 1, 15, "conflict", None), (2, PROBE.name, 1, 20, "ok", "drop"))):
        try:
            replay(*rows)
        except ValueError:
            continue
        raise AssertionError("拒绝日志缺口、重复工具和冲突后的结算")
    for index, value in ((0, 1.5), (1, "unknown"), (1, "restart"), (1, "restricted"), (1, "old-audit"),
                         (2, 0), (2, 1.5), (2, 3), (3, 10), (3, 12.5), (4, "bad"), (4, "withdrawn"),
                         (5, None), (5, "unknown")):
        bad = list(first)
        bad[index] = value
        try:
            replay(bad)
        except ValueError:
            continue
        raise AssertionError(f"未拒绝异常结算 {bad}")
