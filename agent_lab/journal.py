"""临时 SQLite 事件日志。每次演练独占目录，连接关闭后可重新打开。"""

from contextlib import closing, contextmanager
from dataclasses import dataclass, replace
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

from .runtime import Checkpoint, Event, Policies, run


@dataclass(frozen=True)
class Entry:
    task: str
    seq: int
    event: Event


SCHEMA = """
CREATE TABLE IF NOT EXISTS heads (
    task TEXT PRIMARY KEY NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 0)
);
CREATE TABLE IF NOT EXISTS journal (
    task TEXT NOT NULL,
    seq INTEGER NOT NULL CHECK (seq > 0),
    tool TEXT NOT NULL,
    value TEXT NOT NULL,
    PRIMARY KEY (task, seq)
);
"""


@contextmanager
def connect(path=":memory:"):
    with closing(sqlite3.connect(path, isolation_level=None)) as db:
        db.executescript(SCHEMA)
        yield db


def read(db, task: str) -> tuple[Entry, ...]:
    rows = db.execute("SELECT seq, tool, value FROM journal WHERE task = ? ORDER BY seq", (task,))
    return tuple(Entry(task, seq, Event(tool, value)) for seq, tool, value in rows)


def version(db, task: str) -> int | None:
    row = db.execute("SELECT version FROM heads WHERE task = ?", (task,)).fetchone()
    return row[0] if row else None


CASES = {
    "writeback": (7, 29, 30, 31, 32, 33),
    "restart-db": (7, 32), "damaged-db": (7, 32),
    "journal": (29,), "collision": (29,), "stale": (30,), "refresh": (30,),
    "commit-step": (29, 30, 31), "rollback": (29, 30, 31), "write-fault": (29, 30, 31),
}


class WriteFault(RuntimeError):
    """演练在两次写操作之间中断。"""


def save(policy: Policies, db, item: Entry, *, fault=False) -> str:
    if not (policy.append and policy.advance and policy.atomic):
        raise ValueError("原子写入需要 LAB-29、30、31")

    def advance():
        if fault:
            raise WriteFault
        return policy.advance(db, item.task, item.seq - 1)

    return policy.atomic(db, lambda: policy.append(db, item), advance)


def commit_step(policy: Policies, path: Path, case: str) -> tuple[str, ...]:
    seq = 2 if case == "rollback" else 1
    item = Entry("DB-7", seq, run(Policies(), limit=seq).events[-1])
    with connect(path) as db:
        db.execute("INSERT INTO heads VALUES ('DB-7', 0)")
        try:
            outcome = save(policy, db, item, fault=case == "write-fault")
        except WriteFault:
            outcome = "模拟写入中断"
        if db.in_transaction:
            raise ValueError("事务尚未结束")
    with connect(path) as db:
        return (outcome, f"重连后版本 {version(db, item.task)}，日志 {len(read(db, item.task))} 条")


def compete(policy: Policies, path: Path, refresh: bool) -> tuple[str, ...]:
    if policy.advance is None:
        raise ValueError("版本推进需要 LAB-30")
    with connect(path) as left, connect(path) as right:
        left.execute("INSERT INTO heads VALUES ('DB-7', 0)")
        a, b = version(left, "DB-7"), version(right, "DB-7")
        with left:
            left.execute("BEGIN IMMEDIATE")
            first = policy.advance(left, "DB-7", a)
        if refresh:
            b = version(right, "DB-7")
        with right:
            right.execute("BEGIN IMMEDIATE")
            second = policy.advance(right, "DB-7", b)
        return (f"A 预期 {a} 结果 {first}", f"B 预期 {b} 结果 {second}",
                f"最终版本 {version(left, 'DB-7')}")


def recover(policy: Policies, path: Path, gap: bool, *, writeback=False) -> tuple[str, ...]:
    if writeback and not (policy.delta and policy.append and policy.advance and policy.atomic):
        raise ValueError("恢复后写回需要 LAB-07 和 LAB-29 至 33")
    if policy.restore is None or policy.remaining is None:
        raise ValueError("跨进程恢复需要 LAB-07、32")
    subprocess.run([sys.executable, "-m", "agent_lab.seed_journal", str(path.resolve()),
                    "gap" if gap else "normal"], cwd=Path(__file__).resolve().parent.parent,
                   check=True, timeout=15)
    with connect(path) as db, db:
        db.execute("BEGIN")
        head, rows = version(db, "DB-7"), read(db, "DB-7")
    try:
        checkpoint = policy.restore("DB-7", head, rows, 4)
    except ValueError:
        return ("检查点校验失败，未恢复",)
    if not isinstance(checkpoint, Checkpoint):
        raise ValueError("恢复策略必须返回 Checkpoint")
    state = run(policy, checkpoint=checkpoint, limit=4)
    new_calls = state.attempts[len(checkpoint.attempts):]
    lines = (f"恢复版本 {head}，新增调用 {new_calls}", f"{state.result}，累计步数 {state.steps}")
    if not writeback:
        return lines
    history = tuple(state.events)
    additions = policy.delta("DB-7", rows, history)
    with connect(path) as db:
        for item in additions:
            if item.task != "DB-7" or save(policy, db, item) not in ("saved", "duplicate"):
                raise ValueError("写回冲突，停止后续追加")
    with connect(path) as db, db:
        db.execute("BEGIN")
        updated, committed = version(db, "DB-7"), read(db, "DB-7")
    verified = policy.restore("DB-7", updated, committed, 4)
    if verified.events != history or policy.delta("DB-7", committed, history) != ():
        raise ValueError("重新打开数据库后与运行历史不一致")
    return lines + (f"写回 {len(additions)} 条，重连版本 {updated}，再次写回 0 条",)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in ("restart-db", "damaged-db", "writeback"):
        with TemporaryDirectory() as folder:
            return recover(policy, Path(folder) / "agent.db", case == "damaged-db",
                           writeback=case == "writeback")
    if case in ("commit-step", "rollback", "write-fault"):
        with TemporaryDirectory() as folder:
            return commit_step(policy, Path(folder) / "agent.db", case)
    if case in ("stale", "refresh"):
        with TemporaryDirectory() as folder:
            return compete(policy, Path(folder) / "agent.db", case == "refresh")
    if policy.append is None:
        raise ValueError("日志写入需要 LAB-29")
    first = Entry("DB-7", 1, run(Policies(), limit=1).events[0])
    again = first if case == "journal" else replace(first, event=Event("status", "running"))
    actions = []
    with TemporaryDirectory() as folder:
        path = Path(folder) / "agent.db"
        for item in (first, again):
            with connect(path) as db, db:
                db.execute("BEGIN IMMEDIATE")
                actions.append(policy.append(db, item))
        with connect(path) as reader:
            saved = read(reader, first.task)
    return (f"写入结果 {actions}", f"重连后 {saved}")
