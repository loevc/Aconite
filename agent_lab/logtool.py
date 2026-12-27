"""离线日志查询工具，时间单位为相对故障起点的整数分钟。"""

from contextlib import closing
from dataclasses import dataclass
import sqlite3

from .runtime import Policies


@dataclass(frozen=True)
class Query:
    service: str
    minutes: int
    limit: int


BASE = {"service": "api", "minutes": 5}
REQUESTS = {
    "args-default": BASE,
    "args-bool": dict(BASE, limit=True),
    "args-extra": dict(BASE, user="admin"),
}
CASES = {case: (101,) for case in REQUESTS}


@dataclass(frozen=True)
class Scope:
    service: str
    start: int
    end: int
    limit: int


GRANT = Scope("api", 7, 12, 3)
WINDOWS = {
    "scope-clipped": (BASE, 10),
    "scope-exact": (dict(BASE, minutes=3), 10),
    "scope-service": (dict(BASE, service="worker"), 10),
    "scope-empty": (BASE, 17),
    "scope-cap": (dict(BASE, limit=9), 14),
}
CASES.update({case: (101, 102) for case in WINDOWS})


@dataclass(frozen=True)
class Log:
    seq: int
    service: str
    minute: int
    code: str


LOGS = (Log(1, "api", 6, "BOOT"), Log(2, "api", 7, "READY"),
        Log(3, "api", 9, "FULL"), Log(4, "worker", 9, "RETRY"),
        Log(5, "api", 9, "STOP"), Log(6, "api", 10, "RESTART"),
        Log(7, "api", 9, "ALERT"))
SCANS = {"scan-first": 1, "scan-all": 3, "scan-late": 3}
CASES.update({case: (101, 102, 103) for case in SCANS})
WINDOWS.update({case: (BASE, 10) for case in SCANS})
SEARCHES = {
    "find-hit": (5, 1, "STOP"),
    "find-open": (3, 2, "ERROR"),
    "find-clipped": (5, 3, "ERROR"),
    "find-absent": (3, 3, "ERROR"),
}
for name, (minutes, pages, _) in SEARCHES.items():
    CASES[name] = (101, 102, 103, 104)
    WINDOWS[name] = (dict(BASE, minutes=minutes), 10)
    SCANS[name] = pages


def database(rows):
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.execute("CREATE TABLE logs(seq INTEGER PRIMARY KEY, service TEXT, minute INTEGER, code TEXT)")
    db.execute("CREATE INDEX by_service ON logs(service, minute, seq)")
    db.executemany("INSERT INTO logs VALUES (?,?,?,?)", ((r.seq, r.service, r.minute, r.code) for r in rows))
    return db


def scan(policy, case, scope):
    if policy.scanlogs is None:
        raise ValueError("需要 LAB-103")
    watermark = max(r.seq for r in LOGS)
    cursor = None
    result = []
    exhausted = False
    with closing(database(LOGS)) as db:
        for page in range(SCANS[case]):
            if page == 1 and case == "scan-late":
                db.execute("INSERT INTO logs VALUES (8, 'api', 8, 'LATE')")
            rows = policy.scanlogs(db, scope, watermark, cursor)
            if not isinstance(rows, tuple) or len(rows) > scope.limit:
                raise ValueError("无效页或行数超限")
            for row in rows:
                if row not in LOGS or row.service != scope.service or not scope.start <= row.minute < scope.end:
                    raise ValueError("日志不在授权快照中")
                key = (row.minute, row.seq)
                if cursor is not None and key >= cursor:
                    raise ValueError("日志未严格降序")
                cursor = key
                result.append(row)
            if len(rows) < scope.limit:
                exhausted = True
                break
    return tuple(result), exhausted


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.arguments is None:
        raise ValueError("需要 LAB-101")
    args, now = WINDOWS[case] if case in WINDOWS else (REQUESTS[case], 10)
    try:
        query = policy.arguments(args.copy())
    except ValueError:
        return ("arguments=rejected",)
    if not isinstance(query, Query):
        raise ValueError("需要 Query 参数对象")
    trace = (f"service={query.service} minutes={query.minutes} limit={query.limit}",)
    if case not in WINDOWS:
        return trace
    if policy.scope is None:
        raise ValueError("需要 LAB-102")
    scope = policy.scope(query, GRANT, now)
    if scope is None:
        return trace + ("scope=denied",)
    if (not isinstance(scope, Scope) or scope.service != query.service or scope.service != GRANT.service
            or not GRANT.start <= scope.start < scope.end <= GRANT.end
            or not now - query.minutes <= scope.start < scope.end <= now
            or not 0 < scope.limit <= min(query.limit, GRANT.limit)):
        raise ValueError("查询超出请求或授权范围")
    clipped = scope != Scope(query.service, now - query.minutes, now, query.limit)
    trace += (f"window=[{scope.start},{scope.end}) limit={scope.limit} clipped={clipped}",)
    if case in SCANS:
        rows, exhausted = scan(policy, case, scope)
        trace += ("seq=" + ",".join(str(row.seq) for row in rows),)
        if case in SEARCHES:
            if policy.absence is None:
                raise ValueError("需要 LAB-104")
            code = SEARCHES[case][2]
            full_window = (scope.start, scope.end) == (now - query.minutes, now)
            verdict = policy.absence(rows, code, full_window, exhausted)
            if verdict not in ("found", "unknown", "absent"):
                raise ValueError("未知的日志检索结论")
            if verdict == "absent" and (not full_window or not exhausted or any(r.code == code for r in rows)):
                raise ValueError("证据不足以断言未出现")
            if verdict == "found" and not any(r.code == code for r in rows):
                raise ValueError("没有可引用的匹配记录")
            trace += (f"full_window={full_window} exhausted={exhausted}", f"{code}={verdict}")
    return trace
