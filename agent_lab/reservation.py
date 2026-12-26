"""两个执行器通过独立的 SQLite 连接争取一次只读工具调用。"""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier

from .runtime import Policies, run

CASES = {name: (82,) for name in ("reserve-race", "reserve-mismatch", "reserve-restart")}

SCHEMA = """
CREATE TABLE dispatch (
    task TEXT NOT NULL,
    request TEXT NOT NULL,
    tool TEXT NOT NULL,
    owner TEXT,
    PRIMARY KEY (task, request)
)
"""


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.acquire is None:
        raise ValueError("需要 LAB-82")
    previous = "A" if case == "reserve-restart" else None
    workers = (("A", "logs"), ("B", "disk" if case == "reserve-mismatch" else "logs"))
    ready = Barrier(2, timeout=5)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "requests.db"
        with closing(sqlite3.connect(path, isolation_level=None)) as db:
            db.execute(SCHEMA)
            db.execute("INSERT INTO dispatch VALUES ('job', 'r2', 'logs', ?)", (previous,))

        def compete(pair):
            worker, tool = pair
            with closing(sqlite3.connect(path, isolation_level=None)) as conn:
                ready.wait()
                won = policy.acquire(conn, "job", "r2", tool, worker)
                if type(won) is not bool or conn.in_transaction:
                    raise ValueError("需要已提交的布尔结果")
                return won

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = tuple(pool.map(compete, workers))
        with closing(sqlite3.connect(path)) as db:
            rows = db.execute("SELECT task, request, tool, owner FROM dispatch").fetchall()

    winners = [pair for pair, won in zip(workers, results) if won]
    if len(winners) != int(previous is None):
        raise ValueError("新占位数量错误")
    owner = previous or winners[0][0]
    if rows != [("job", "r2", "logs", owner)] or any(tool != "logs" for _, tool in winners):
        raise ValueError("占位与授权记录不符")
    if not winners:
        return (f"owner={owner}", "tools=", "reconcile")
    state = run(Policies(), select=lambda _: winners[0][1], limit=1)
    return (f"owner={owner}", "tools=" + ",".join(state.attempts))
