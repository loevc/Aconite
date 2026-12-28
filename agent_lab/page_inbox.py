"""模拟两个续发者向同一个本地分页收件箱投递。"""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

from .localized_report import LOST_KEY, SAMPLE_MESSAGES, PageKey


CASES = {"inbox-demo": (), "inbox-race": (283,), "inbox-conflict": (283,),
         "inbox-gap": (283,), "inbox-repeat": (283,)}


@contextmanager
def inbox():
    with TemporaryDirectory() as directory:
        path = Path(directory) / "pages.sqlite"
        with closing(sqlite3.connect(path)) as db:
            db.execute("""CREATE TABLE pages(
                delivery TEXT NOT NULL, revision INTEGER NOT NULL, number INTEGER NOT NULL,
                body TEXT NOT NULL, PRIMARY KEY(delivery, revision, number))""")
            db.execute("INSERT INTO pages VALUES ('d7', 4, 1, ?)", (SAMPLE_MESSAGES[0],))
            db.commit()
        yield path


def rows(db):
    return tuple(db.execute("SELECT * FROM pages ORDER BY delivery, revision, number"))


def attempt(path, receive, key, body, start=None):
    with closing(sqlite3.connect(path)) as db:
        if start is not None:
            start.wait(timeout=5)
        with db:
            db.execute("BEGIN IMMEDIATE")
            before = rows(db)
            status = receive(db, key, body)
            if not db.in_transaction:
                raise ValueError("事务由收件箱管理")
            after = rows(db)
            if status == "accepted":
                record = (key.delivery, key.revision, key.number, body)
                if after != tuple(sorted((*before, record))):
                    raise ValueError("接收结果与新增页不一致")
            elif status not in ("duplicate", "conflict", "gap") or after != before:
                raise ValueError("非首次接收不可修改收件箱")
        return status


def race(path, receive, bodies):
    start = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(attempt, path, receive, LOST_KEY, body, start) for body in bodies]
        return tuple(job.result() for job in jobs)


def play(policy, case):
    if case == "inbox-demo":
        return ("第 1 页已入库。A、B 都看到第 2 页确定未送达，于是同时续发。",
                "若两者正文不同，后到者能否覆盖先到者？第 3 页先到时又该怎么办？")
    receive = policy.receive_page
    if receive is None:
        raise ValueError("需要 LAB-283")
    with inbox() as path:
        if case in ("inbox-race", "inbox-conflict"):
            second = SAMPLE_MESSAGES[1] if case == "inbox-race" else "另一份正文"
            results = race(path, receive, (SAMPLE_MESSAGES[1], second))
            expected = "duplicate" if case == "inbox-race" else "conflict"
            if sorted(results) != ["accepted", expected]:
                raise ValueError("并发投递应恰好新增一页，并区分重放与冲突")
            trace = [f"A={results[0]}，B={results[1]}"]
        else:
            order = (3, 2, 3) if case == "inbox-gap" else (2, 3, 2)
            trace = []
            for n in order:
                status = attempt(path, receive, PageKey("d7", 4, n), SAMPLE_MESSAGES[n - 1])
                trace.append(f"第 {n} 页 {status}")
        with closing(sqlite3.connect(path)) as db:
            return (*trace, "已提交页码 " + ",".join(str(row[2]) for row in rows(db)))
