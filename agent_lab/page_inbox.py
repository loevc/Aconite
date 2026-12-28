"""模拟两个续发者向同一个本地分页收件箱投递。"""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier

from .localized_report import LOST_KEY, SAMPLE_MESSAGES, PageKey


CASES = {"inbox-demo": (), "inbox-race": (283,), "inbox-conflict": (283,),
         "inbox-gap": (283,), "inbox-repeat": (283,)}
CASES.update({"inbox-publish-demo": (), "inbox-publish-partial": (284,), "inbox-publish-ready": (284,),
              "inbox-publish-old": (284,), "inbox-publish-hole": (284,), "inbox-publish-flow": (283, 284)})


@contextmanager
def inbox():
    with TemporaryDirectory() as directory:
        path = Path(directory) / "pages.sqlite"
        with closing(sqlite3.connect(path)) as db:
            db.execute("""CREATE TABLE pages(
                delivery TEXT NOT NULL, revision INTEGER NOT NULL, number INTEGER NOT NULL,
                body TEXT NOT NULL, PRIMARY KEY(delivery, revision, number))""")
            db.execute("INSERT INTO pages VALUES ('d7', 4, 1, ?)", (SAMPLE_MESSAGES[0],))
            db.execute("""CREATE TABLE published(
                delivery TEXT PRIMARY KEY, revision INTEGER NOT NULL, total INTEGER NOT NULL)""")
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


def visible_pages(db, delivery):
    return tuple(db.execute("""
        SELECT p.revision, p.number, p.body FROM published h
        JOIN pages p ON p.delivery=h.delivery AND p.revision=h.revision
        WHERE h.delivery=? AND p.number BETWEEN 1 AND h.total ORDER BY p.number
    """, (delivery,)))


def publish_once(path, publish, revision, total):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        before = rows(db)
        heads = {d: (r, n) for d, r, n in db.execute("SELECT * FROM published")}
        status = publish(db, "d7", revision, total)
        if not db.in_transaction or rows(db) != before:
            raise ValueError("发布不得改写页面或结束事务")
        if status == "published":
            if "d7" in heads and revision <= heads["d7"][0]:
                raise ValueError("发布版本必须前进")
            numbers = [n for d, r, n, _ in before if d == "d7" and r == revision]
            if len(numbers) != total or any(n != i for i, n in enumerate(numbers, 1)):
                raise ValueError("不能发布不完整的报告")
            heads["d7"] = (revision, total)
        elif status not in ("pending", "conflict", "duplicate", "stale"):
            raise ValueError("未知发布结果")
        if heads != {d: (r, n) for d, r, n in db.execute("SELECT * FROM published")}:
            raise ValueError("发布指针与返回状态不一致")
        return status


def publish_scene(policy, case):
    if case == "inbox-publish-demo":
        return ("第 3 版完整可读。第 4 版声明有三页，目前只收到前两页。",
                "读者此时应看到哪个版本？如果第 4 版发布后又收到第 3 版的发布请求呢？")
    if policy.publish_report is None:
        raise ValueError("需要 LAB-284")
    with inbox() as path:
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("INSERT INTO pages VALUES ('d7', 3, 1, '旧版结论')")
            db.execute("INSERT INTO published VALUES ('d7', 3, 1)")
            db.execute("INSERT INTO pages VALUES ('d7', 4, 2, ?)", (SAMPLE_MESSAGES[1],))
            if case == "inbox-publish-hole":
                db.execute("INSERT INTO pages VALUES ('d7', 4, 4, '越界页')")
            elif case in ("inbox-publish-ready", "inbox-publish-old"):
                db.execute("INSERT INTO pages VALUES ('d7', 4, 3, ?)", (SAMPLE_MESSAGES[2],))

        def preview(revision, total):
            status = publish_once(path, policy.publish_report, revision, total)
            with closing(sqlite3.connect(path)) as reader:
                pages = visible_pages(reader, "d7")
            return f"{status}，读者可见 " + "、".join(f"v{r}/{n} {body}" for r, n, body in pages)

        trace = [preview(4, 3)]
        if case == "inbox-publish-flow":
            if policy.receive_page is None:
                raise ValueError("需要 LAB-283")
            attempt(path, policy.receive_page, PageKey("d7", 4, 3), SAMPLE_MESSAGES[2])
            trace.append(preview(4, 3))
        elif case == "inbox-publish-old":
            trace.append(preview(3, 1))
        return tuple(trace)


@dataclass(frozen=True)
class Bookmark:
    delivery: str
    revision: int
    total: int
    next_page: int


@dataclass(frozen=True)
class Reading:
    revision: int
    number: int
    body: str
    bookmark: Bookmark | None


CASES.update({"inbox-read-demo": (), "inbox-read-next": (285,), "inbox-read-restart": (285,),
              "inbox-read-expired": (285,), "inbox-read-replay": (285,), "inbox-read-flow": (284, 285)})


def read_turn(path, read, bookmark):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        head = db.execute("SELECT revision, total FROM published WHERE delivery='d7'").fetchone()
        result = read(db, "d7", bookmark)
        if not db.in_transaction:
            raise ValueError("读取不得结束调用方事务")
        revision, total, number = (*head, 1) if bookmark is None else (
            bookmark.revision, bookmark.total, bookmark.next_page)
        row = db.execute("SELECT body FROM pages WHERE delivery='d7' AND revision=? AND number=?",
                         (revision, number)).fetchone()
        if row is None:
            if result is not None:
                raise ValueError("旧页缺失，不得拼接新版本")
            return None
        if not isinstance(result, Reading) or (result.revision, result.number, result.body) != (revision, number, row[0]):
            raise ValueError("读取结果与指定版本或页码不一致")
        if number == total:
            if result.bookmark is not None:
                raise ValueError("末页不可继续")
        elif result.bookmark != Bookmark("d7", revision, total, number + 1):
            raise ValueError("书签未指向同版下一页")
        return result


def read_scene(policy, case):
    if case == "inbox-read-demo":
        return ("用户读完第 3 版第一页后，第 4 版发布。用户说“继续”。",
                "如果旧版第二页已经清理，能否直接展示新版第二页？")
    if policy.read_report is None:
        raise ValueError("需要 LAB-285")
    with inbox() as path:
        with closing(sqlite3.connect(path)) as db, db:
            db.executemany("INSERT INTO pages VALUES ('d7', 3, ?, ?)", ((1, "旧版观察"), (2, "旧版结论")))
            db.execute("INSERT INTO pages VALUES ('d7', 4, 2, '新版结论')")
            db.execute("INSERT INTO published VALUES ('d7', 3, 2)")
        first = read_turn(path, policy.read_report, None)
        if case == "inbox-read-flow":
            if policy.publish_report is None:
                raise ValueError("需要 LAB-284")
            if publish_once(path, policy.publish_report, 4, 2) != "published":
                raise ValueError("第 4 版应当发布成功")
        else:
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE published SET revision=4 WHERE delivery='d7'")
                if case == "inbox-read-expired":
                    db.execute("DELETE FROM pages WHERE delivery='d7' AND revision=3")
        cursor = None if case == "inbox-read-restart" else first.bookmark
        readings = [first, read_turn(path, policy.read_report, cursor)]
        if case == "inbox-read-replay":
            readings.append(read_turn(path, policy.read_report, cursor))
        return tuple(f"v{r.revision}/{r.number} {r.body}" if r else "书签已失效，请从最新版重新阅读。"
                     for r in readings)


def play(policy, case):
    if case.startswith("inbox-read-"):
        return read_scene(policy, case)
    if case.startswith("inbox-publish-"):
        return publish_scene(policy, case)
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
