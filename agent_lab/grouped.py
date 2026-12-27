"""合并同一批已授权的日志查询。仅使用模拟数据。"""

from contextlib import closing
from dataclasses import dataclass

from .logtool import LOGS, Log, Scope, database
from .runtime import Policies


@dataclass(frozen=True)
class Request:
    key: str
    authority: str
    watermark: int
    scope: Scope


OLD = Request("old", "job-a", 7, Scope("api", 7, 9, 1))
NEW = Request("new", "job-a", 7, Scope("api", 8, 11, 2))
LAST = Request("last", "job-a", 7, Scope("api", 9, 10, 1))
PRIVATE = Request("private", "job-b", 7, LAST.scope)
EARLY = Request("early", "job-a", 5, LAST.scope)
GROUPS = {
    "group-overlap": (NEW, OLD, LAST),
    "group-separate": (LAST, PRIVATE, EARLY),
    "group-gap": (OLD, Request("far", "job-a", 7, Scope("api", 10, 11, 1))),
}
CASES = {case: (105,) for case in GROUPS}
SHARED = {"share-range": GROUPS["group-overlap"], "share-snapshot": (LAST, EARLY)}
CASES.update({case: (105, 106) for case in SHARED})


def read(db, group):
    first = group[0]
    start = min(r.scope.start for r in group)
    end = max(r.scope.end for r in group)
    rows = db.execute(
        "SELECT seq, service, minute, code FROM logs "
        "WHERE service = ? AND minute >= ? AND minute < ? AND seq <= ? "
        "ORDER BY minute DESC, seq DESC",
        (first.scope.service, start, end, first.watermark),
    )
    return tuple(Log(*row) for row in rows)


def distribute(policy, group, rows):
    if policy.distribute is None:
        raise ValueError("需要 LAB-106")
    result = policy.distribute(group, rows)
    if not isinstance(result, dict) or result.keys() != {r.key for r in group}:
        raise ValueError("请求与结果键不符")
    by_seq = {row.seq: row for row in rows}
    for request in group:
        ids = result[request.key]
        scope = request.scope
        if not isinstance(ids, tuple) or len(ids) > scope.limit:
            raise ValueError("单个请求超限")
        if any(type(i) is not int or i not in by_seq for i in ids) or len(set(ids)) != len(ids):
            raise ValueError("无效或重复的日志编号")
        for i in ids:
            row = by_seq[i]
            if (row.service != scope.service or i > request.watermark
                    or not scope.start <= row.minute < scope.end):
                raise ValueError("日志越过子请求范围")
    return result


def batches(policy, requests):
    if policy.coalesce is None:
        raise ValueError("需要 LAB-105")
    groups = policy.coalesce(requests)
    if not isinstance(groups, tuple) or any(not isinstance(g, tuple) or not g for g in groups):
        raise ValueError("需要非空分组组成的元组")
    indices = [i for group in groups for i in group]
    if any(type(i) is not int for i in indices) or sorted(indices) != list(range(len(requests))):
        raise ValueError("分组遗漏或重复请求")
    for group in groups:
        members = tuple(requests[i] for i in group)
        if len({(r.authority, r.watermark, r.scope.service) for r in members}) != 1:
            raise ValueError("不能跨授权、快照或服务合并")
        intervals = sorted((r.scope.start, r.scope.end) for r in members)
        end = intervals[0][1]
        for start, stop in intervals[1:]:
            if start > end:
                raise ValueError("合并范围存在未授权空隙")
            end = max(end, stop)
    return tuple(tuple(requests[i] for i in group) for group in groups)


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in SHARED:
        requests = SHARED[case]
        groups = batches(policy, requests)
        answers = {}
        with closing(database(LOGS)) as db:
            for group in groups:
                answers.update(distribute(policy, group, read(db, group)))
        return (f"reads={len(groups)}",) + tuple(f"{r.key}={answers[r.key]}" for r in requests)
    groups = batches(policy, GROUPS[case])
    return tuple("group=" + ",".join(r.key for r in group) for group in groups)
