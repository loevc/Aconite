"""LAB-31 · 把观察追加和版本推进放在同一事务中。

db 使用 isolation_level=None。若已有事务，抛 ValueError，保持调用方事务不变。
否则显式开启 BEGIN IMMEDIATE，在同一连接上依次调用 append() 和 advance()。
append 返回 duplicate 或 conflict 时回滚，原样返回该状态且不调用 advance。
只有 inserted 才继续。advance 返回 False 则回滚并返回 stale，True 则提交返回 saved。
回调返回其他值时回滚并抛 ValueError。回调抛异常则回滚并原样传播。
提示　类似 Spring 事务拦截器。正常返回 False 不会触发异常回滚，注意每个出口。
复盘　如果先提交日志再更新版本，下一轮重投可能永远卡在哪个分支？
"""

from collections.abc import Callable
import sqlite3

from .journal import WriteFault, connect

HOOK = "atomic"


def solve(db: sqlite3.Connection, append: Callable[[], str], advance: Callable[[], bool]) -> str:
    raise NotImplementedError("TODO LAB-31")


def check():
    with connect() as db:
        db.execute("CREATE TABLE probe (label TEXT)")
        fault = WriteFault("写后故障")
        for first, second, outcome in (("duplicate", True, "duplicate"), ("conflict", True, "conflict"),
                                       ("inserted", False, "stale"), ("inserted", fault, fault),
                                       (fault, True, fault), ("unknown", True, ValueError),
                                       ("inserted", 1, ValueError), ("inserted", True, "saved")):
            calls = []

            def record(label, result):
                assert db.in_transaction, "回调在事务外执行"
                calls.append(label)
                db.execute("INSERT INTO probe VALUES (?)", (label,))
                if result is fault:
                    raise fault
                return result

            statements = []
            db.set_trace_callback(statements.append)
            try:
                actual = solve(db, lambda: record("log", first), lambda: record("head", second))
            except WriteFault as exc:
                assert exc is fault and outcome is fault, "保留原异常"
            except ValueError:
                assert outcome is ValueError, "意外拒绝"
            else:
                assert actual == outcome, (actual, outcome)
            finally:
                db.set_trace_callback(None)
            assert any(" ".join(s.upper().split()).startswith("BEGIN IMMEDIATE")
                       for s in statements), "需提前取得写锁"
            assert not db.in_transaction, "事务未结束"
            assert calls == (["log", "head"] if first == "inserted" else ["log"]), calls
            rows = db.execute("SELECT label FROM probe ORDER BY rowid").fetchall()
            assert rows == ([("log",), ("head",)] if outcome == "saved" else []), rows
        db.execute("BEGIN")
        try:
            solve(db, lambda: "inserted", lambda: True)
        except ValueError:
            assert db.in_transaction, "不要结束外层事务"
        else:
            raise AssertionError("不接受嵌套事务")
