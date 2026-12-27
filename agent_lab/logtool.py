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


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if policy.arguments is None:
        raise ValueError("需要 LAB-101")
    try:
        query = policy.arguments(REQUESTS[case].copy())
    except ValueError:
        return ("arguments=rejected",)
    if not isinstance(query, Query):
        raise ValueError("需要 Query 参数对象")
    return (f"service={query.service} minutes={query.minutes} limit={query.limit}",)
