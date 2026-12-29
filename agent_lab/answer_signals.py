"""LAB-337 在临时 SQLite 库中演示跨进程变化序号。"""

import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from dataclasses import astuple, dataclass, replace
from pathlib import Path

from .answer_delivery import AnswerSignal, Audience, create_audiences, create_payloads
from .page_inbox import inbox

WRITER_EXIT = 37
READER = Audience("北", "甲", "T7")


def prepare(path):
    with closing(sqlite3.connect(path)) as db, db:
        create_audiences(db)
        create_payloads(db)
        db.execute("""CREATE TABLE answer_changes(
            tenant TEXT, viewer TEXT, ticket TEXT, revision INTEGER NOT NULL,
            PRIMARY KEY(tenant, viewer, ticket))""")
        for viewer in ("甲", "乙"):
            db.execute("INSERT INTO answer_grants VALUES ('北',?,'T7',3,7,1)", (viewer,))
            db.execute("INSERT INTO answer_changes VALUES ('北',?,'T7',0)", (viewer,))
        db.execute("""CREATE TRIGGER signal_payload AFTER INSERT ON answer_payloads BEGIN
            UPDATE answer_changes SET revision=revision+1 WHERE (tenant,viewer,ticket) IN
            (SELECT tenant,viewer,ticket FROM answer_index WHERE entry=NEW.entry);
            END""")
        db.execute("""CREATE TRIGGER signal_grant AFTER UPDATE OF epoch,version,enabled ON answer_grants
            WHEN OLD.epoch!=NEW.epoch OR OLD.version!=NEW.version OR OLD.enabled!=NEW.enabled BEGIN
            UPDATE answer_changes SET revision=revision+1
            WHERE tenant=NEW.tenant AND viewer=NEW.viewer AND ticket=NEW.ticket;
            END""")


def write_fixture(path, mode):
    db = sqlite3.connect(path)
    db.execute("BEGIN IMMEDIATE")
    if mode == "revoke":
        db.execute("UPDATE answer_grants SET enabled=0 WHERE viewer='甲'")
    else:
        viewer = "乙" if mode == "other" else "甲"
        db.execute("INSERT INTO answer_index VALUES (91,'北',?,'T7',3,7)", (viewer,))
        db.execute("INSERT INTO answer_payloads VALUES (91,'symptom','[8]')")
    if mode != "rollback":
        db.commit()
    # 专用写入子进程在发送进程内通知之前退出。
    os._exit(WRITER_EXIT)


def run_writer(path, mode):
    result = subprocess.run([sys.executable, "-m", "agent_lab.answer_signals", str(path), mode],
                            cwd=Path(__file__).resolve().parents[1], timeout=15, check=False)
    if result.returncode != WRITER_EXIT:
        raise RuntimeError(f"写入进程未到达预期断点，退出码 {result.returncode}")


def revision(path, who):
    with closing(sqlite3.connect(path)) as db:
        return db.execute("SELECT revision FROM answer_changes WHERE tenant=? AND viewer=? AND ticket=?",
                          astuple(who)).fetchone()[0]


def signal_scene(policy, case):
    mode = case.removeprefix("trace-signal-")
    signal = AnswerSignal()
    with inbox() as path:
        prepare(path)
        if mode == "demo":
            run_writer(path, "flow")
            return (f"写入进程提交后退出。本地序号 {signal.revision()}，甲的持久序号 {revision(path, READER)}。",
                    "本地等待超时后，应从哪里判断是否需要重新查询？")
        if policy.durable_wait is None:
            raise ValueError("需要 LAB-337")
        events = []

        def local():
            events.append("本地")
            return signal.revision()

        def durable():
            events.append("磁盘")
            return revision(path, READER)

        def pause(seen):
            if seen != 0 or events != ["本地", "磁盘"]:
                raise ValueError("先记录本地序号，再检查持久序号")
            events.append("等待")
            run_writer(path, mode)
            return signal.wait_after(seen, 0)

        def wait_after(seen):
            if seen != 0 or events:
                raise ValueError("只能等待一次初始版本")
            return policy.durable_wait(seen, local, durable, pause)

        if mode in ("rollback", "other"):
            if wait_after(0) is not False:
                raise ValueError("回滚或其他读者的变更不应唤醒当前请求")
            line = "没有当前读者的已提交变化"
        else:
            if policy.await_answer is None or (mode == "flow" and policy.audience_answer is None):
                raise ValueError("需要 LAB-336，读取正文还需 LAB-331")
            probes = []

            def probe():
                probes.append(1)
                with closing(sqlite3.connect(path)) as db, db:
                    db.execute("PRAGMA query_only=ON")
                    db.execute("BEGIN")
                    if not db.execute("SELECT enabled FROM answer_grants WHERE viewer='甲'").fetchone()[0]:
                        return "unavailable", None
                    if mode == "revoke":
                        return "pending", None

                    def load(entry):
                        label, raw = db.execute("SELECT label,refs FROM answer_payloads WHERE entry=?", (entry,)).fetchone()
                        return label, tuple(json.loads(raw))

                    answer = policy.audience_answer(db, READER, 3, 7, load)
                    return ("answered", answer) if answer else ("pending", None)

            outcome = policy.await_answer(2, lambda: revision(path, READER), probe, wait_after)
            expected = ("unavailable", None) if mode == "revoke" else ("answered", ("symptom", (8,)))
            if outcome != expected or len(probes) != 2:
                raise ValueError("变化后必须重新查询并核对权限")
            line = f"第二次查询返回 {outcome[0]}"
        if events != ["本地", "磁盘", "等待", "磁盘"]:
            raise ValueError("本地超时后仍需重新读取持久序号")
        return (" → ".join(events), line)


@dataclass(frozen=True)
class Subscription:
    who: Audience
    epoch: int
    version: int
    seen: int


def checked_poll(db, poll, subscriptions):
    statements = []
    db.set_trace_callback(statements.append)
    try:
        result = poll(db, subscriptions)
    finally:
        db.set_trace_callback(None)
    if len(statements) != int(bool(subscriptions)) or not db.in_transaction or db.total_changes:
        raise ValueError("非空批次只允许在原只读快照中执行一条查询")
    return result


def fanout_scene(policy, case):
    if case == "trace-fanout-demo":
        return ("甲的两个窗口订阅同一工单，分别见过序号 0 和 1。乙的另一份订阅停在序号 0。",
                "只有甲的工单推进到 1。一次查询应通知哪些窗口？")
    if policy.poll_subscriptions is None:
        raise ValueError("需要 LAB-338")
    base = Subscription(READER, 3, 7, 0)
    bob = replace(base, who=replace(READER, viewer="乙"))
    other = replace(base, who=replace(READER, ticket="T8"))
    flow = case == "trace-fanout-flow"
    with inbox() as path:
        prepare(path)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("INSERT INTO answer_grants VALUES ('北','甲','T8',3,7,1)")
            db.execute("INSERT INTO answer_changes VALUES ('北','甲','T8',0)")
        if case == "trace-fanout-regrant":
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE answer_grants SET enabled=0 WHERE viewer='甲' AND ticket='T7'")
                db.execute("UPDATE answer_grants SET enabled=1,epoch=4 WHERE viewer='甲' AND ticket='T7'")
            batch = (base, replace(base, epoch=4, seen=1), bob, other)
            expected = ((0, "stale"), (1, "changed"))
        elif case == "trace-fanout-reset":
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("DELETE FROM answer_changes WHERE ticket='T8'")
            batch = (other, bob, replace(base, seen=6))
            expected = ((0, "reset"), (2, "reset"))
        else:
            run_writer(path, "flow")
            batch = (bob, base, other, replace(base, seen=1), base)
            expected = ((1, "changed"), (4, "changed"))
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            events = checked_poll(db, policy.poll_subscriptions, batch)
            if events != expected:
                raise ValueError("检查授权优先级、各窗口已见序号和原始下标")
        if not flow:
            return (f"一次查询检查 {len(batch)} 个订阅", f"调度事件 {events}",)
        if policy.audience_answer is None:
            raise ValueError("需要 LAB-331")
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("UPDATE answer_grants SET enabled=0 WHERE viewer='甲' AND ticket='T7'")
        opened = []

        def forbidden(entry):
            opened.append(entry)
            raise ValueError("收到变化通知不代表仍有权读取")

        for index, _ in events:
            item = batch[index]
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
                answer = policy.audience_answer(db, item.who, item.epoch, item.version, forbidden)
                if answer is not None or opened:
                    raise ValueError("撤权后不得打开正文")
        return ("一次查询唤醒两个窗口，读取前撤权，两个窗口均未打开正文",)


def rotate_scene(policy, case):
    if case == "trace-rotate-demo":
        return ("70 个窗口，每轮只查 32 个。只有 69 号窗口发生变化。",
                "从 0 开始，前两轮都没有事件。第三轮该从哪里开始？")
    if policy.rotate_subscriptions is None:
        raise ValueError("需要 LAB-339")
    items = tuple(Subscription(replace(READER, ticket=f"job-{i}"), 3, 7, 0) for i in range(70))
    if case == "trace-rotate-fair":
        rounds = ((0, 32, (items[:32],), ()),
                  (32, 64, (items[32:64],), ()),
                  (64, 26, (items[64:] + items[:26],), ((69, "changed"),)))
        changes = {"job-69"}
    else:
        rounds = ((65, 59, (items[65:] + items[:27], items[27:59]),
                   ((69, "changed"), (0, "changed"), (31, "changed"))),)
        changes = {"job-69", "job-0", "job-31", "job-64"}

    def run(poll):
        lines = []
        calls = []

        def record(group):
            calls.append(group)
            return poll(group)

        for start, end, groups, expected in rounds:
            calls.clear()
            result = policy.rotate_subscriptions(items, start, len(groups), record)
            if tuple(calls) != groups or result != (end, expected):
                raise ValueError(f"从 {start} 开始，检查分批、事件顺序和下一轮起点")
            lines.append(f"起点 {start} → {end}，查询 {len(groups)} 次，事件 {expected}")
        return tuple(lines)

    if case != "trace-rotate-flow":
        return run(lambda group: tuple((i, "changed") for i, item in enumerate(group)
                                       if item.who.ticket in changes))
    if policy.poll_subscriptions is None:
        raise ValueError("需要 LAB-338")
    with inbox() as path:
        prepare(path)
        with closing(sqlite3.connect(path)) as db, db:
            for item in items:
                ticket = item.who.ticket
                db.execute("INSERT INTO answer_grants VALUES ('北','甲',?,3,7,1)", (ticket,))
                db.execute("INSERT INTO answer_changes VALUES ('北','甲',?,?)", (ticket, int(ticket in changes)))
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            return run(lambda group: checked_poll(db, policy.poll_subscriptions, group))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("flow", "other", "rollback", "revoke"):
        raise SystemExit(2)
    write_fixture(sys.argv[1], sys.argv[2])
