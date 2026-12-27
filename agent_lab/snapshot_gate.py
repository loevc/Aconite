"""预检后并发修改授权。两个 SQLite 连接分别模拟 Agent 和管理端。"""

from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory

from .runtime import Policies, SAMPLES


SCHEMA = """
CREATE TABLE access_rule(
    ticket TEXT PRIMARY KEY, host TEXT NOT NULL, generation INTEGER NOT NULL,
    enabled INTEGER NOT NULL
);
CREATE TABLE reading(
    host TEXT NOT NULL, tool TEXT NOT NULL, value TEXT NOT NULL,
    PRIMARY KEY(host, tool)
);
CREATE TABLE inbox(
    ticket TEXT NOT NULL, turn TEXT NOT NULL, generation INTEGER NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(ticket, turn)
);
INSERT INTO access_rule VALUES ('DB-7','alpha',3,1), ('DB-8','beta',3,1);
INSERT INTO reading VALUES ('beta','logs','healthy');
"""
SINGLE = {"gate-live": (), "gate-off": (0,), "gate-return": (0, 1)}
CASES = {name: (175,) for name in SINGLE}
CASES["gate-demo"] = ()
PAIRS = {"pair-repair": (), "pair-revoke": (0,), "pair-restore": (0, 1)}
CASES.update({case: (175, 176) for case in PAIRS})
DELIVERIES = {"inbox-repair": (), "inbox-revoke": (0,), "inbox-restore": (0, 1)}
CASES.update({case: (175, 176, 177) for case in DELIVERIES})


@contextmanager
def store():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "tools.db"
        with closing(sqlite3.connect(path, isolation_level=None, timeout=0)) as agent, \
                closing(sqlite3.connect(path, isolation_level=None, timeout=0)) as admin:
            if agent.execute("PRAGMA journal_mode=WAL").fetchone()[0] != "wal":
                raise RuntimeError("演练需要 SQLite WAL")
            admin.executescript(SCHEMA)
            admin.executemany("INSERT INTO reading VALUES ('alpha',?,?)", SAMPLES.items())
            yield agent, admin


def toggle(admin, enabled):
    admin.execute("UPDATE access_rule SET enabled=?, generation=generation+1 WHERE ticket='DB-7'",
                  (enabled,))


def collect(policy, agent, admin, flags):
    if policy.read_snapshot is None:
        raise ValueError("需要 LAB-176")
    tools = ("logs", "disk")
    seen = []

    def read(tool):
        if not agent.in_transaction or len(seen) >= len(tools) or tool != tools[len(seen)]:
            raise ValueError("请在同一事务中依次读取 logs 和 disk")
        value = policy.guarded_read(agent, "DB-7", 3, tool)
        seen.append(tool)
        if len(seen) == 1:
            admin.execute("UPDATE reading SET value='40%' WHERE host='alpha' AND tool='disk'")
            for flag in flags:
                toggle(admin, flag)
        return value

    result = policy.read_snapshot(agent, tools, read)
    if agent.in_transaction:
        raise ValueError("读取事务未结束")
    return result


def deliver(policy, agent, admin, flags):
    if policy.deliver_snapshot is None:
        raise ValueError("需要 LAB-177")
    pair = collect(policy, agent, admin, flags)
    if pair is None:
        return ("incomplete",)
    if not isinstance(pair, tuple) or len(pair) != 2 or not all(isinstance(x, str) for x in pair):
        raise ValueError("要求完整的两项工具读数")
    payload = json.dumps(dict(zip(("logs", "disk"), pair)), ensure_ascii=False)
    inserted = policy.deliver_snapshot(agent, "DB-7", 3, "turn-1", payload)
    rows = admin.execute("SELECT ticket, generation, turn, payload FROM inbox").fetchall()
    if agent.in_transaction or type(inserted) is not bool or inserted != bool(rows):
        raise ValueError("返回结果和已提交的收件箱记录不符")
    if not inserted:
        return ("withheld",)
    if rows != [("DB-7", 3, "turn-1", payload)]:
        raise ValueError("收件箱记录与原始批次不符")
    return ("inbox=" + rows[0][3],)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    with store() as (agent, admin):
        if case == "gate-demo":
            trace = []
            for flag in (None, 0, 1):
                if flag is not None:
                    toggle(admin, flag)
                row = agent.execute("SELECT generation,enabled FROM access_rule WHERE ticket='DB-7'")
                version, active = row.fetchone()
                trace.append(f"DB-7 generation={version} enabled={active}")
            return tuple(trace)
        if policy.guarded_read is None:
            raise ValueError("需要 LAB-175")
        if case in DELIVERIES:
            return deliver(policy, agent, admin, DELIVERIES[case])
        if case in PAIRS:
            pair = collect(policy, agent, admin, PAIRS[case])
            return ("incomplete" if pair is None else "buffered=" + ",".join(pair),)
        for flag in SINGLE[case]:
            toggle(admin, flag)
        value = policy.guarded_read(agent, "DB-7", 3, "logs")
        return ("blocked" if value is None else f"logs={value}",)
