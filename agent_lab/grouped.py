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
STREAMS = {
    "rows-short": (NEW, LAST),
    "rows-deep": (NEW, OLD, LAST),
    "rows-boundary": (Request("wide", "job-a", 7, Scope("api", 7, 11, 1)),
                      Request("tail", "job-a", 7, Scope("api", 9, 11, 5))),
}
CASES.update({case: (105, 106, 107) for case in STREAMS})
AUDITS = ("compare-equal", "compare-drop", "compare-order")
STREAMS.update({case: STREAMS["rows-deep"] for case in AUDITS})
CASES.update({case: (105, 106, 107, 108) for case in AUDITS})


@dataclass(frozen=True)
class Difference:
    key: str
    position: int | None
    expected: int | None
    actual: int | None


def audit(policy, db, requests, answers, case):
    if policy.discrepancies is None:
        raise ValueError("需要 LAB-108")
    reference = {}
    for request in requests:
        scope = request.scope
        rows = db.execute(
            "SELECT seq FROM logs WHERE service=? AND minute>=? AND minute<? AND seq<=? "
            "ORDER BY minute DESC, seq DESC LIMIT ?",
            (scope.service, scope.start, scope.end, request.watermark, scope.limit),
        )
        reference[request.key] = tuple(row[0] for row in rows)
    candidate = answers.copy()
    if case == "compare-drop":
        candidate["old"] = ()
    elif case == "compare-order":
        candidate["new"] = candidate["new"][::-1]
    changes = policy.discrepancies(reference.copy(), candidate.copy())
    if not isinstance(changes, tuple) or not all(isinstance(d, Difference) for d in changes):
        raise ValueError("需要差异记录元组")
    if bool(changes) != (reference != candidate):
        raise ValueError("差异判定与逐单查询不符")
    return changes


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
    return (Log(*row) for row in rows)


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


def stream(policy, group, source):
    if policy.satisfied is None:
        raise ValueError("需要 LAB-107")
    seen = []
    result = {r.key: () for r in group}
    for row in source:
        seen.append(row)
        result = distribute(policy, group, tuple(seen))
        done = policy.satisfied(group, result.copy(), row)
        if type(done) is not bool:
            raise ValueError("停止决策应为布尔值")
        if done:
            break
    return result, len(seen)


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
    if case in SHARED or case in STREAMS:
        requests = STREAMS[case] if case in STREAMS else SHARED[case]
        groups = batches(policy, requests)
        answers = {}
        consumed = 0
        with closing(database(LOGS)) as db:
            for group in groups:
                source = read(db, group)
                if case in STREAMS:
                    result, count = stream(policy, group, source)
                    consumed += count
                else:
                    result = distribute(policy, group, tuple(source))
                answers.update(result)
            if case in AUDITS:
                changes = audit(policy, db, requests, answers, case)
                return (f"shared_reads={len(groups)} reference_reads={len(requests)}",
                        f"differences={changes}", "release=hold" if changes else "release=ok")
        trace = (f"reads={len(groups)}",)
        if case in STREAMS:
            trace += (f"rows={consumed}",)
        return trace + tuple(f"{r.key}={answers[r.key]}" for r in requests)
    groups = batches(policy, GROUPS[case])
    return tuple("group=" + ",".join(r.key for r in group) for group in groups)
