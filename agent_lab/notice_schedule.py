"""以虚拟秒推进通知调度，避免练习依赖真实等待和网络。"""

import sqlite3
from contextlib import closing
from dataclasses import dataclass

from .notice_effects import KEY, wake
from .notice_inbox import ROW, prepare, rows
from .page_inbox import inbox


@dataclass(frozen=True)
class NoticeSlot:
    key: tuple[str, str]
    due: int
    failures: int = 0


@dataclass(frozen=True)
class NoticeTick:
    pending: tuple[NoticeSlot, ...]
    parked: tuple[tuple[str, str], ...]


def checkpoint_fixture(path):
    prepare(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE schedule(
            position INTEGER PRIMARY KEY, batch_id TEXT NOT NULL, token TEXT NOT NULL,
            due INTEGER, failures INTEGER NOT NULL, UNIQUE(batch_id, token))""")
        db.executemany("INSERT INTO notices VALUES (?,?,?,?,?,?,?,?,?,?)",
                       [(KEY[0], token, *ROW[2:-1], int(token == "D")) for token in "HGFEDCBA"])
        db.executemany("INSERT INTO schedule VALUES (?,?,?,?,?)", [
            (1, KEY[0], "B", 20, 2), (2, KEY[0], "C", None, 4),
            (3, KEY[0], "D", 4, 1), (4, KEY[0], "E", 12, 3),
            (5, KEY[0], "F", 10, 1), (6, KEY[0], "A", 12, 1),
            (7, KEY[0], "gone", None, 4)])


def read_checkpoint(path, restore, now):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        statements = []
        db.set_trace_callback(statements.append)
        try:
            return restore(db, now)
        finally:
            db.set_trace_callback(None)
            if not db.in_transaction or len(statements) > 1:
                raise AssertionError("恢复时最多使用一次查询，并保持原事务")


def restore_scene(policy, case):
    if case == "trace-restore-demo":
        return ("第 12 秒重启。B 退避到第 20 秒，C 已隔离，D 已确认，G 刚入队。",
                "只加载上次保存的队列会漏掉谁？只看收件箱的 done 又会误调度谁？")
    if policy.restore_notices is None:
        raise ValueError("需要 LAB-347")
    with inbox() as path:
        checkpoint_fixture(path)
        if case == "trace-restore-corrupt":
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE schedule SET failures=2 WHERE token='C'")
            try:
                read_checkpoint(path, policy.restore_notices, 12)
            except ValueError:
                return ("隔离记录的失败次数与到期时间矛盾，本次恢复已中止。",)
            raise ValueError("损坏的隔离记录不能当成新任务")
        restored = read_checkpoint(path, policy.restore_notices, 12)
    a, b, c, e, f, g, h = ((KEY[0], token) for token in "ABCEFGH")
    pending = (NoticeSlot(f, 10, 1), NoticeSlot(e, 12, 3), NoticeSlot(a, 12, 1),
               NoticeSlot(g, 12), NoticeSlot(h, 12), NoticeSlot(b, 20, 2))
    if restored != NoticeTick(pending, (c,)):
        raise ValueError("检查完成状态、隔离名单、原有顺序和新增窗口")
    lines = ("第 12 秒恢复顺序 F E A G H B。C 仍隔离，D 已完成。",)
    if case != "trace-restore-flow":
        return lines
    if policy.tick_notices is None:
        raise ValueError("需要 LAB-346")
    calls = []

    def execute(key):
        calls.append(key)
        return "retry" if key == e else "applied"

    tick = policy.tick_notices(restored.pending, 12, 32, execute)
    if calls != [f, e, a, g, h] or tick != NoticeTick((pending[-1],), (e,)):
        raise ValueError("恢复后沿用原失败次数，不能执行未到期或已隔离的通知")
    return lines + ("E 第四次失败，新加入隔离名单。B 仍等待第 20 秒。",)


def backoff_scene(policy, case):
    if case == "trace-backoff-demo":
        return ("A 和 B 在第 10 秒到期，C 在第 11 秒到期，每次只能执行一条。",
                "先执行的 A 超时，至少等两秒才能再试。第 11 秒和第 12 秒该执行谁？")
    if policy.tick_notices is None:
        raise ValueError("需要 LAB-346")
    a, b, c = (KEY[0], "A"), (KEY[0], "B"), (KEY[0], "C")
    if case == "trace-backoff-park":
        calls = []

        def unavailable(key):
            calls.append(key)
            return "retry"

        pending = (NoticeSlot(a, 10),)
        for now, due, count in ((10, 12, 1), (12, 16, 2), (16, 24, 3), (24, None, 4)):
            result = policy.tick_notices(pending, now, 1, unavailable)
            expected = NoticeTick((), (a,)) if due is None else NoticeTick((NoticeSlot(a, due, count),), ())
            if result != expected or calls != [a] * count:
                raise ValueError("检查退避时长和第四次失败后的隔离名单")
            pending = result.pending
        return ("A 在第 10、12、16、24 秒尝试，连续失败四次，移交人工检查。",)

    def schedule(execute):
        pending = (NoticeSlot(c, 11), NoticeSlot(a, 10), NoticeSlot(b, 10))
        calls = []

        def run(key):
            calls.append(key)
            return execute(key)

        later = NoticeSlot(a, 12, 1)
        steps = ((10, a, (NoticeSlot(b, 10), NoticeSlot(c, 11), later)),
                 (11, b, (NoticeSlot(c, 11), later)), (12, c, (later,)), (13, a, ()))
        for now, key, rest in steps:
            calls.clear()
            result = policy.tick_notices(pending, now, 1, run)
            if calls != [key] or result != NoticeTick(rest, ()):
                raise ValueError(f"第 {now} 秒应先处理最早到期的通知，保留未执行项")
            pending = result.pending
        return ("第 10 秒 A 超时。第 11、12 秒依次执行 B、C，第 13 秒重试 A。",)

    if case == "trace-backoff-fair":
        results = iter(("retry", "applied", "done", "applied"))
        return schedule(lambda key: next(results))
    if policy.execute_notice is None:
        raise ValueError("需要 LAB-345")
    with inbox() as path:
        prepare(path)
        writes = []

        def downstream(key, status):
            writes.append(wake(path.with_name("effects.sqlite"), key, status))
            if len(writes) == 1:
                raise TimeoutError("下游已登记，但回执丢失")
            return True

        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.executemany("INSERT INTO notices VALUES (?,?,?,?,?,?,?,?,?,?)",
                           [(*key, *ROW[2:]) for key in (a, b, c)])
            lines = schedule(lambda key: policy.execute_notice(db, key, downstream))
        if writes != [1, 1, 1, 0] or rows(path) != [(*key, *ROW[2:-1], 1) for key in (a, b, c)]:
            raise ValueError("重试需沿用原键，三条通知都应确认完成")
        return lines + ("下游调用四次，新增三条唤醒记录。",)
