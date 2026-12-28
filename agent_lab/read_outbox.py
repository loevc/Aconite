"""在菜单日志所在的 SQLite 数据库保存续读任务。"""

import sqlite3
from contextlib import closing
from dataclasses import dataclass, replace

from .page_inbox import Bookmark, DISK, PICK_TWO, append_once, inbox, read_turn, seed_menu_log


CASES = {"outbox-demo": (), "outbox-restart": (292, 294), "outbox-abort": (292, 294),
         "outbox-replay": (292, 294), "outbox-stale": (292, 294)}


def create_outbox(db):
    db.execute("""CREATE TABLE read_outbox(
        menu_id TEXT NOT NULL, message_id TEXT NOT NULL, delivery TEXT NOT NULL,
        revision INTEGER NOT NULL, total INTEGER NOT NULL, next_page INTEGER NOT NULL,
        PRIMARY KEY(menu_id, message_id))""")


def pending(db):
    return tuple(db.execute("SELECT * FROM read_outbox ORDER BY menu_id, message_id"))


def snapshot(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("BEGIN")
        return tuple(db.execute("SELECT * FROM menu_log ORDER BY menu_id, seq")), pending(db)


CASES.update({"outbox-send-demo": (), "outbox-send-ok": (285, 295), "outbox-send-lost": (285, 295),
              "outbox-send-missing": (285, 295), "outbox-send-conflict": (285, 295),
              "outbox-send-flow": (285, 292, 294, 295)})


class Receiver:
    """模拟独立接收端，其记录在发送方重启后仍然存在。"""

    def __init__(self, lose_ack=False):
        self.records = {}
        self.lose_ack = lose_ack

    def receive(self, key, mark, body):
        if key in self.records:
            return "duplicate" if self.records[key] == (mark, body) else "conflict"
        self.records[key] = (mark, body)
        if self.lose_ack:
            self.lose_ack = False
            raise TimeoutError("已收录，确认丢失")
        return "accepted"


def finish_read(path, key, mark):
    with closing(sqlite3.connect(path)) as db, db:
        result = db.execute("""DELETE FROM read_outbox WHERE menu_id=? AND message_id=?
            AND delivery=? AND revision=? AND total=? AND next_page=?""",
                            (*key, mark.delivery, mark.revision, mark.total, mark.next_page))
        return result.rowcount == 1


def deliver_once(path, policy, receiver, trace, guard=None):
    jobs = snapshot(path)[1]
    if len(jobs) != 1:
        raise ValueError("场景要求恰好一条续读待办")
    menu, message, *fields = jobs[0]
    key, mark = (menu, message), Bookmark(*fields)
    events = []

    def read(bookmark):
        if events or bookmark != mark:
            raise ValueError("必须按原书签读取一次")
        if guard is not None:
            guard("read", key, mark)
        page = read_turn(path, policy.read_report, mark, mark.delivery)
        events.append(page)
        return page

    def send(identity, bookmark, body):
        if (len(events) != 1 or events[0] is None
                or (identity, bookmark, body) != (key, mark, events[0].body)):
            raise ValueError("发送内容必须来自本次读取，且只能发送一次")
        if guard is not None:
            guard("send", key, mark)
        try:
            result = receiver.receive(identity, bookmark, body)
        except TimeoutError:
            events.append("timeout")
            trace.append("接收端已保存，发送端等待确认超时。")
            raise
        events.append(result)
        trace.append(f"回执 {result}")
        return result

    def finish(identity, bookmark):
        if (len(events) != 2 or events[1] not in ("accepted", "duplicate")
                or (identity, bookmark) != (key, mark)):
            raise ValueError("尚未确认对应的待办")
        removed = finish_read(path, identity, bookmark)
        events.append(removed)
        return removed

    result = policy.deliver_read(key, mark, read, send, finish)
    trace.append(f"本轮 {result}，剩余待办 {len(snapshot(path)[1])} 条")
    return result, events


def send_scene(policy, case):
    key = ("m4", "b")
    mark = DISK.bookmark
    body = "磁盘结论"
    receiver = Receiver(lose_ack=case in ("outbox-send-demo", "outbox-send-lost", "outbox-send-flow"))
    if case == "outbox-send-demo":
        try:
            receiver.receive(key, mark, body)
        except TimeoutError as exc:
            first = str(exc)
        second = receiver.receive(key, mark, body)
        return (f"第一次发送，{first}。", f"同键重投得到 {second}，接收端共 {len(receiver.records)} 条。")
    if policy.deliver_read is None or policy.read_report is None:
        raise ValueError("需要 LAB-285 和 LAB-295")
    flow = case == "outbox-send-flow"
    with inbox() as path:
        seed_menu_log(path, "inbox-restore-open" if flow else "inbox-restore-done")
        with closing(sqlite3.connect(path)) as db, db:
            create_outbox(db)
            db.execute("INSERT INTO published VALUES ('d7',5,1)")
            db.execute("INSERT INTO pages VALUES ('d7',5,1,'新版结论')")
            if case != "outbox-send-missing":
                db.execute("INSERT INTO pages VALUES ('d7',4,2,?)", (body,))
            if not flow:
                db.execute("INSERT INTO read_outbox VALUES ('m4','b','d7',4,2,2)")
        if flow:
            if policy.enqueue_read is None or policy.append_menu is None:
                raise ValueError("需要 LAB-292 和 LAB-294")

            def submit(db, reply, version, status):
                return policy.enqueue_read(db, reply, version, mark, policy.append_menu)

            if append_once(path, submit, PICK_TWO, "selected") != "appended":
                raise ValueError("未提交选择")
        before = snapshot(path)
        if before[1] != (("m4", "b", "d7", 4, 2, 2),):
            raise ValueError("待办未固定原书签")
        trace = ["当前已发布 v5，待办指向 v4 第 2 页。"]
        if case == "outbox-send-conflict":
            receiver.receive(key, mark, "已有其他正文")
        result, events = deliver_once(path, policy, receiver, trace)
        if case == "outbox-send-ok":
            if (result != "done" or events[1:] != ["accepted", True]
                    or snapshot(path) != (before[0], ()) or receiver.records != {key: (mark, body)}):
                raise ValueError("首次收录后应清理对应待办并保留菜单日志")
            return tuple(trace)
        if snapshot(path) != before:
            raise ValueError("未获得成功回执时必须保留待办")
        if case == "outbox-send-missing":
            if result != "missing" or events != [None] or receiver.records:
                raise ValueError("原页缺失时不能替换正文")
        elif case == "outbox-send-conflict":
            if result != "conflict" or events[1:] != ["conflict"] or receiver.records[key][1] != "已有其他正文":
                raise ValueError("同键不同正文不能确认")
        else:
            if result != "retry" or events[1:] != ["timeout"]:
                raise ValueError("确认超时应交给下一轮处理")
            trace.append("模拟发送方重启，从数据库重新加载待办。")
            result, events = deliver_once(path, policy, receiver, trace)
            if (result != "done" or events[1:] != ["duplicate", True]
                    or snapshot(path) != (before[0], ()) or receiver.records != {key: (mark, body)}):
                raise ValueError("重投后应仅保留一份原页并清除待办")
            trace.append("接收端仅保存一份磁盘结论。")
        return tuple(trace)


@dataclass(frozen=True)
class ReadGrant:
    recipient: str
    key: tuple[str, str]
    mark: Bookmark
    epoch: int
    expires: int


class DeliveryDenied(Exception):
    """本次尝试失去授权。"""


GRANT = ReadGrant("reader-7", ("m4", "b"), DISK.bookmark, 3, 11)
GUARD_CASES = {
    # 读前授权、发送前授权、应放行的检查次数
    "outbox-guard-owner": (replace(GRANT, recipient="reader-8"), None, 0),
    "outbox-guard-revoke": (GRANT, None, 1),
    "outbox-guard-expire": (GRANT, GRANT, 1),
    "outbox-guard-regrant": (GRANT, replace(GRANT, epoch=4, expires=20), 1),
    "outbox-guard-renew": (GRANT, replace(GRANT, expires=20), 2),
}
CASES["outbox-guard-demo"] = ()
CASES.update({name: (285, 295, 296) for name in GUARD_CASES})


def guard_scene(policy, case):
    if case == "outbox-guard-demo":
        return ("第 10 刻获准读页，授权代次为 3。发送前权限被撤销，又重新授予，代次变为 4。",
                "两次检查都能看到有效授权。第 10 刻读出的正文还能直接发送吗？")
    if policy.guard_read is None or policy.read_report is None or policy.deliver_read is None:
        raise ValueError("需要 LAB-285、LAB-295 和 LAB-296")
    first, second, allowed = GUARD_CASES[case]
    receiver = Receiver()
    trace = []
    checks = []

    def guard(stage, key, mark):
        index = len(checks)
        if index > 1 or stage != ("read", "send")[index]:
            raise ValueError("授权检查顺序不正确")
        current = (first, second)[index]
        prior = checks[0] if index else None
        tick = 10 + index
        decision = policy.guard_read(stage, GRANT.recipient, key, mark, tick, current, prior)
        checks.append(decision)
        label = "读页" if stage == "read" else "发送"
        if index < allowed:
            if not isinstance(decision, ReadGrant) or decision != current:
                raise ValueError("有效授权应返回当前快照")
            trace.append(f"第 {tick} 刻允许{label}，授权代次 {decision.epoch}")
        else:
            if decision is not None:
                raise ValueError("未通过复核，不应放行")
            trace.append(f"第 {tick} 刻阻止{label}")
            raise DeliveryDenied

    with inbox() as path:
        seed_menu_log(path, "inbox-restore-done")
        with closing(sqlite3.connect(path)) as db, db:
            create_outbox(db)
            db.execute("INSERT INTO read_outbox VALUES ('m4','b','d7',4,2,2)")
            db.execute("INSERT INTO pages VALUES ('d7',4,2,'磁盘结论')")
        before = snapshot(path)
        try:
            result, events = deliver_once(path, policy, receiver, trace, guard)
        except DeliveryDenied:
            if (allowed == 2 or len(checks) != allowed + 1 or checks[-1] is not None
                    or snapshot(path) != before or receiver.records):
                raise ValueError("拒绝后不可发送或清理待办")
            trace.append("本轮结束，未投递，保留原待办。")
        else:
            if (allowed != 2 or len(checks) != 2 or result != "done" or events[1:] != ["accepted", True]
                    or snapshot(path) != (before[0], ()) or receiver.records != {GRANT.key: (GRANT.mark, "磁盘结论")}):
                raise ValueError("授权复核与投递结果不一致")
        return tuple(trace)


def play(policy, case):
    if case.startswith("outbox-guard-"):
        return guard_scene(policy, case)
    if case.startswith("outbox-send-"):
        return send_scene(policy, case)
    if case == "outbox-demo":
        return ("用户选了第二项。Agent 提交 selected 后，尚未读取磁盘报告就退出了。",
                "重启后，同一消息只会得到 replay。要继续读原来的那一页，提交时还得保存什么？")
    if policy.enqueue_read is None or policy.append_menu is None:
        raise ValueError("需要 LAB-292 和 LAB-294")
    with inbox() as path:
        seed_menu_log(path, "inbox-restore-open")
        with closing(sqlite3.connect(path)) as db:
            create_outbox(db)
            if case == "outbox-abort":
                db.execute("""CREATE TRIGGER reject_job BEFORE INSERT ON read_outbox
                    BEGIN SELECT RAISE(ABORT, 'job rejected'); END""")
        before = snapshot(path)

        def submit(db, reply, version, status):
            return policy.enqueue_read(db, reply, version, DISK.bookmark, policy.append_menu)

        if case == "outbox-abort":
            try:
                append_once(path, submit, PICK_TWO, "selected")
            except sqlite3.IntegrityError as exc:
                if str(exc) != "job rejected":
                    raise
            else:
                raise ValueError("写入失败必须通知事务调用方")
            if snapshot(path) != before:
                raise ValueError("写入失败后仍有残留")
            return ("模拟待办写入失败，事务已回滚。", "重新打开数据库，菜单仍可作答，待办 0 条。")

        stale = case == "outbox-stale"
        result = append_once(path, submit, PICK_TWO, "selected", 0 if stale else 1)
        if stale:
            if result != "stale" or snapshot(path) != before:
                raise ValueError("旧版本不得留下续读任务")
            return ("stale，菜单和待办均未改变。",)
        logs, jobs = snapshot(path)
        if result != "appended" or jobs != (("m4", "b", "d7", 4, 2, 2),):
            raise ValueError("提交选择时未保存正确的书签快照")
        trace = ["已提交选择，模拟读页前退出。", "重启后找到 1 条待办，磁盘报告 d7 v4 第 2 页。"]
        if case == "outbox-replay":
            if (append_once(path, submit, PICK_TWO, "selected") != "replay"
                    or snapshot(path) != (logs, jobs)):
                raise ValueError("重放改变了已提交的数据")
            trace.append("重投收到 replay，仍只有原来的一条待办。")
        return tuple(trace)
