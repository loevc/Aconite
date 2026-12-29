"""LAB-350 串联通知执行、恢复和版本化发布。"""

import sqlite3
from contextlib import closing

from .notice_effects import KEY, wake
from .notice_schedule import NoticeSlot, NoticeTick, schedule_rows
from .page_inbox import inbox
from .schedule_version import attempt, revision, version_fixture

B, C, E = ((KEY[0], token) for token in "BCE")
BEFORE = NoticeTick((NoticeSlot(E, 12, 3), NoticeSlot(B, 20, 2)), (C,))
AFTER = NoticeTick((), (C, B))
FIRST = NoticeTick((NoticeSlot(B, 20, 2),), ())
EMPTY = NoticeTick((), ())


def cycle_scene(policy, case):
    if case == "trace-cycle-demo":
        return ("甲读到第 7 版，执行 E 并确认成功。乙抢先发布第 8 版，隔离了 B。",
                "甲若只改版本号就重交旧计划，会把谁放回队列？重算时还需要唤醒 E 吗？")
    if policy.schedule_cycle is None:
        raise ValueError("需要 LAB-350")
    if case == "trace-cycle-flow":
        return integrated_cycle(policy)
    busy = case == "trace-cycle-busy"
    calls = []
    snapshots = iter(((7, BEFORE), (8, AFTER)))

    def load():
        calls.append("load")
        return next(snapshots)

    def advance(pending):
        calls.append(pending)
        return FIRST if pending else EMPTY

    def publish(version, parked, tick):
        calls.append((version, parked, tick))
        return version == 8 and not busy

    result = policy.schedule_cycle(load, advance, publish, 2)
    expected = ["load", BEFORE.pending, (7, (C,), FIRST), "load", (), (8, (C, B), EMPTY)]
    if calls != expected or result != (None if busy else 9):
        raise ValueError("冲突后重新读取和计算，保留最新隔离名单，并遵守尝试次数上限")
    return ("两次均冲突，交还控制权，等待下次调度。" if busy else
            "重读第 8 版，E 已完成，B 已隔离。甲成功发布第 9 版。",)


def integrated_cycle(policy):
    hooks = (policy.execute_notice, policy.tick_notices, policy.restore_notices,
             policy.save_notices, policy.publish_schedule)
    if any(hook is None for hook in hooks):
        raise ValueError("需要 LAB-345 至 LAB-349")
    with inbox() as path:
        version_fixture(path)
        reads, plans, writes, effects = [], [], [], []

        def load():
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("PRAGMA query_only=ON")
                db.execute("BEGIN")
                snapshot = revision(db), policy.restore_notices(db, 12)
                reads.append(snapshot)
                return snapshot

        def downstream(key, status):
            effects.append((key, status, wake(path.with_name("effects.sqlite"), key, status)))
            return True

        def run(key):
            with closing(sqlite3.connect(path, isolation_level=None)) as db:
                return policy.execute_notice(db, key, downstream)

        def advance(pending):
            plans.append(pending)
            return policy.tick_notices(pending, 12, 1, run)

        def publish(version, parked, tick):
            if not writes:
                # 固定插入一次竞争写入，模拟乙已核对并隔离 B。
                with closing(sqlite3.connect(path)) as rival, rival:
                    rival.execute("UPDATE schedule SET due=NULL, failures=4, position=8 WHERE token='B'")
                    rival.execute("UPDATE schedule_version SET revision=8")
            writes.append((version, parked, tick))
            with closing(sqlite3.connect(path)) as db:
                return attempt(db, policy.publish_schedule, version,
                               lambda conn: policy.save_notices(conn, parked, tick))

        result = policy.schedule_cycle(load, advance, publish, 2)
        if result != 9 or reads != [(7, BEFORE), (8, AFTER)] or plans != [BEFORE.pending, ()]:
            raise ValueError("冲突后须从同一读快照重新取得版本和进度")
        if writes != [(7, (C,), FIRST), (8, (C, B), EMPTY)] or effects != [(E, "changed", 1)]:
            raise ValueError("只唤醒 E 一次，第二次发布须保留乙的隔离决定")
        with closing(sqlite3.connect(path)) as db:
            if revision(db) != 9 or schedule_rows(path) != [(1, *C, None, 4), (2, *B, None, 4)]:
                raise ValueError("核对最终版本及隔离顺序")
    return ("发布尝试两次，E 只唤醒一次。第 9 版保留 C 和 B 的隔离记录。",)
