"""离线日志查询工具，时间单位为相对故障起点的整数分钟。"""

from dataclasses import dataclass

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
    return trace + (f"window=[{scope.start},{scope.end}) limit={scope.limit} clipped={clipped}",)
