"""合并同一批已授权的日志查询。仅使用模拟数据。"""

from dataclasses import dataclass

from .logtool import Scope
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
    groups = batches(policy, GROUPS[case])
    return tuple("group=" + ",".join(r.key for r in group) for group in groups)
