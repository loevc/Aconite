"""接收方用同一个 SQLite 文件保存本地授权与已收录的报告页。"""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from threading import Barrier
from types import MappingProxyType

from .memory import Citation
from .page_inbox import inbox
from .read_outbox import GRANT


CASES = {"receive-demo": (), "receive-revoke": (297,), "receive-repeat": (297,),
         "receive-race": (297,), "receive-flow": (296, 297)}
SENT = replace(GRANT, expires=20)


def create_receiver(db):
    db.execute("""CREATE TABLE grants(
        recipient TEXT NOT NULL, menu_id TEXT NOT NULL, message_id TEXT NOT NULL,
        delivery TEXT NOT NULL, revision INTEGER NOT NULL, total INTEGER NOT NULL,
        next_page INTEGER NOT NULL, epoch INTEGER NOT NULL, expires INTEGER NOT NULL,
        PRIMARY KEY(recipient, menu_id, message_id))""")
    db.execute("""CREATE TABLE received(
        recipient TEXT NOT NULL, menu_id TEXT NOT NULL, message_id TEXT NOT NULL,
        delivery TEXT NOT NULL, revision INTEGER NOT NULL, total INTEGER NOT NULL,
        next_page INTEGER NOT NULL, body TEXT NOT NULL,
        PRIMARY KEY(recipient, menu_id, message_id))""")


def target(grant):
    mark = grant.mark
    return grant.recipient, *grant.key, mark.delivery, mark.revision, mark.total, mark.next_page


def store_grant(db, grant):
    db.execute("INSERT OR REPLACE INTO grants VALUES (?,?,?,?,?,?,?,?,?)",
               (*target(grant), grant.epoch, grant.expires))


def records(db, table):
    if table not in ("grants", "received"):
        raise ValueError("未知接收表")
    return tuple(db.execute(f"SELECT * FROM {table} ORDER BY recipient, menu_id, message_id"))


def receive_once(path, accept, ticket, body, now, start=None):
    with closing(sqlite3.connect(path)) as db:
        if start is not None:
            start.wait(timeout=5)
        with db:
            db.execute("BEGIN IMMEDIATE")
            grants = records(db, "grants")
            expected = records(db, "received")
            result = accept(db, ticket, body, now)
            if not db.in_transaction or records(db, "grants") != grants:
                raise ValueError("不得结束事务或修改授权")
            if result == "accepted":
                expected = tuple(sorted((*expected, (*target(ticket), body))))
            elif result not in ("denied", "duplicate", "conflict"):
                raise ValueError("未知接收结果")
            if records(db, "received") != expected:
                raise ValueError("收录内容与回执不一致")
        return result


def race_receivers(path, accept):
    start = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [pool.submit(receive_once, path, accept, SENT, "磁盘结论", 12, start) for _ in range(2)]
        return tuple(job.result() for job in jobs)


CASES.update({"receive-open-demo": (), "receive-open-owner": (298,), "receive-open-expire": (298,),
              "receive-open-retarget": (298,), "receive-open-snapshot": (298,), "receive-open-flow": (297, 298)})


def query_open(db, open_read, recipient, key, now):
    statements = []
    db.set_trace_callback(statements.append)
    try:
        result = open_read(db, recipient, key, now)
    finally:
        db.set_trace_callback(None)
    if not db.in_transaction or len(statements) != 1:
        raise ValueError("每次打开只能执行一条查询，事务由调用方管理")
    if result is not None and type(result) is not str:
        raise ValueError("只能返回正文或 None")
    return result


def revoke_during_read(path, admin, probe):
    # WAL 允许旧读取快照存续时，另一连接提交撤销。
    with closing(sqlite3.connect(path)) as reader:
        reader.execute("PRAGMA query_only=ON")
        with reader:
            reader.execute("BEGIN")
            first = probe(reader)
            with admin:
                admin.execute("DELETE FROM grants")
            still_open = probe(reader)
        with reader:
            reader.execute("BEGIN")
            fresh = probe(reader)
    return first, still_open, fresh


def open_scene(policy, case):
    with inbox() as path, closing(sqlite3.connect(path)) as admin:
        admin.execute("PRAGMA journal_mode=WAL")
        with admin:
            create_receiver(admin)
            store_grant(admin, SENT)
        if case == "receive-open-demo":
            counts = revoke_during_read(path, admin, lambda db: db.execute("SELECT count(*) FROM grants").fetchone()[0])
            return (f"撤销前授权数 {counts[0]}，另一连接提交撤销后，原事务看到 {counts[1]}，新事务看到 {counts[2]}。",
                    "用户再次点击历史链接时，应该沿用哪一份快照？")
        if policy.open_read is None:
            raise ValueError("需要 LAB-298")
        body = "磁盘结论"
        if case == "receive-open-flow":
            if policy.accept_read is None:
                raise ValueError("需要 LAB-297")
            if receive_once(path, policy.accept_read, SENT, body, 12) != "accepted":
                raise ValueError("未成功收录原页")
        else:
            with admin:
                admin.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)", (*target(SENT), body))

        def probe(db, now=13, recipient=SENT.recipient):
            return query_open(db, policy.open_read, recipient, SENT.key, now)

        if case == "receive-open-snapshot":
            if revoke_during_read(path, admin, probe) != (body, body, None):
                raise ValueError("读取结果与事务快照不一致")
            return ("旧事务两次可见，重新打开后不可见。",)

        def click(now=13, recipient=SENT.recipient):
            with closing(sqlite3.connect(path)) as reader, reader:
                reader.execute("PRAGMA query_only=ON")
                reader.execute("BEGIN")
                return probe(reader, now, recipient)

        if click() != body:
            raise ValueError("有效授权应允许打开原页")
        if case == "receive-open-owner":
            hidden = click(recipient="reader-8")
        elif case == "receive-open-expire":
            hidden = click(now=SENT.expires)
        else:
            with admin:
                if case == "receive-open-retarget":
                    store_grant(admin, replace(SENT, mark=replace(SENT.mark, revision=5)))
                else:
                    admin.execute("DELETE FROM grants")
            hidden = click(14)
        if hidden is not None:
            raise ValueError("不应暴露正文或记录存在性")
        trace = ["首次打开成功。", "再次打开，内容不可用。"]
        if case == "receive-open-flow":
            with admin:
                store_grant(admin, replace(SENT, epoch=4))
            if click(15) != body:
                raise ValueError("同页重新授权后应可打开")
            trace.append("同页重新授权后恢复可见，无需重新投递。")
        return tuple(trace)


NETWORK_GRANT = replace(SENT, key=("m5", "b"), mark=replace(SENT.mark, delivery="d8"))
REPORTS = {SENT.key: "磁盘检查\n未发现磁盘故障\n\n剩余空间 42%",
           NETWORK_GRANT.key: "网络检查\n连接超时"}
SOURCES = MappingProxyType({"A": SENT.key, "B": NETWORK_GRANT.key, "C": SENT.key})
DISK_LINE = Citation("A", "未发现磁盘故障")
NET_LINE = Citation("B", "连接超时")
LINE_CASES = {
    # 提议、预期行号、允许读取的页面顺序
    "receive-quote-negation": ((Citation("A", "发现磁盘故障"), NET_LINE), None, (SENT.key,)),
    "receive-quote-unknown": ((DISK_LINE, Citation("X", "其他记录")), None, ()),
    "receive-quote-revoke": ((DISK_LINE, NET_LINE), None, (SENT.key, NETWORK_GRANT.key)),
    "receive-quote-flow": ((DISK_LINE, NET_LINE, Citation("C", "剩余空间 42%")),
                           (2, 2, 4), (SENT.key, NETWORK_GRANT.key)),
}
CASES["receive-quote-demo"] = ()
CASES.update({name: (298, 299) for name in LINE_CASES})


def render_lines(policy, claims, sources, open_page):
    """模型提议摘录。最终展示的字符取自本轮已授权的正文。"""
    pages = {}

    def load(key):
        if key not in sources.values() or key in pages:
            raise ValueError("只允许按实际来源读取一次")
        body = open_page(key)
        pages[key] = None if body is None else body.split("\n")
        return body

    positions = policy.verify_lines(claims, sources, load)
    if positions is None:
        return ("当前证据不足，无法核实这组引用。",), None
    if type(positions) is not tuple or len(positions) != len(claims) or not 1 <= len(claims) <= 5:
        raise ValueError("引用数量或行号格式无效")
    rendered = []
    seen = set()
    for claim, number in zip(claims, positions):
        key = sources.get(claim.key)
        lines = pages.get(key)
        if not lines or type(number) is not int or not 1 <= number <= len(lines):
            raise ValueError("引用没有对应的可读原文")
        text = lines[number - 1]
        if text != claim.quote or not text.strip() or "\r" in text or (key, text) in seen:
            raise ValueError("引用与原文不一致或重复")
        seen.add((key, text))
        rendered.append(f"[{claim.key} 第 {number} 行] {text}")
    return tuple(rendered), positions


def quote_scene(policy, case):
    if case == "receive-quote-demo":
        candidate = LINE_CASES["receive-quote-negation"][0][0].quote
        return (f"报告原文「{DISK_LINE.quote}」，模型摘录「{candidate}」。",
                f"子串检查结果为 {candidate in DISK_LINE.quote}。直接展示会改变哪一处结论？")
    if policy.verify_lines is None or policy.open_read is None:
        raise ValueError("需要 LAB-298 和 LAB-299")
    claims, expected, order = LINE_CASES[case]
    revoked = case == "receive-quote-revoke"
    with inbox() as path, closing(sqlite3.connect(path)) as db:
        with db:
            create_receiver(db)
            for grant in (SENT, NETWORK_GRANT):
                store_grant(db, grant)
                db.execute("INSERT INTO received VALUES (?,?,?,?,?,?,?,?)", (*target(grant), REPORTS[grant.key]))
        if revoked:
            with db:
                db.execute("DELETE FROM grants WHERE menu_id=?", (NETWORK_GRANT.key[0],))
        reads = []

        def open_page(key):
            if len(reads) >= len(order) or key != order[len(reads)]:
                raise ValueError("预检或读取顺序不符合要求")
            reads.append(key)
            body = query_open(db, policy.open_read, SENT.recipient, key, 13)
            if body != (None if revoked and key == NETWORK_GRANT.key else REPORTS[key]):
                raise ValueError("页面内容与当前授权不一致")
            return body

        with db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            rendered, positions = render_lines(policy, claims, SOURCES, open_page)
        if tuple(reads) != order or positions != expected:
            raise ValueError("引用核验结果或读取次数不符合场景")
        return rendered


def play(policy, case):
    if case.startswith("receive-quote-"):
        return quote_scene(policy, case)
    if case.startswith("receive-open-"):
        return open_scene(policy, case)
    if case == "receive-demo":
        return ("第 11 刻发送端通过复核。第 12 刻撤销事务提交。第 13 刻消息抵达接收端。",
                "如果这是一次重投，接收端应该先查授权，还是先告诉发送端这条消息曾经收录过？")
    accept = policy.accept_read
    if accept is None:
        raise ValueError("需要 LAB-297")
    with inbox() as path, closing(sqlite3.connect(path)) as admin:
        with admin:
            create_receiver(admin)
            store_grant(admin, SENT)
        if case == "receive-race":
            outcomes = race_receivers(path, accept)
            if sorted(outcomes) != ["accepted", "duplicate"] or len(records(admin, "received")) != 1:
                raise ValueError("同时抵达的两份相同消息只能收录一次")
            return (f"两个连接分别得到 {outcomes[0]} 和 {outcomes[1]}，共收录 1 条。",)
        if case == "receive-flow":
            if policy.guard_read is None:
                raise ValueError("需要 LAB-296")
            args = SENT.recipient, SENT.key, SENT.mark
            prior = policy.guard_read("read", *args, 10, GRANT, None)
            sent = policy.guard_read("send", *args, 11, SENT, prior)
            if prior != GRANT or sent != SENT:
                raise ValueError("发送端应允许连续续期")
            with admin:
                store_grant(admin, replace(SENT, epoch=4))
            if receive_once(path, accept, sent, "磁盘结论", 13) != "denied":
                raise ValueError("在途旧授权不得跨代使用")
            return ("读页与发送复核通过。", "在途期间重新授权，接收端拒绝旧代次，收录 0 条。")
        trace = []
        if case == "receive-repeat":
            for body, expected in (("磁盘结论", "accepted"), ("磁盘结论", "duplicate"), ("其他", "conflict")):
                outcome = receive_once(path, accept, SENT, body, 11)
                if outcome != expected:
                    raise ValueError("未正确区分首次、重复与冲突")
                trace.append(outcome)
        with admin:
            admin.execute("DELETE FROM grants")
        if receive_once(path, accept, SENT, "磁盘结论", 13) != "denied":
            raise ValueError("撤销后不得透露历史收录状态")
        return (*trace, f"撤销后 denied，已保存 {len(records(admin, 'received'))} 条。")
