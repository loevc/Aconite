"""LAB-236 工具结果已解码，回答发出前用户又改口了。

requests 是收件时保留的请求，按发送顺序排列，编号唯一。states 按编号给出
ready、pending 或 invalid。active 是发送回答前重新计算的连续授权起点。
每个服务与工具组合只考虑最后发出的请求，同轮按元组中的先后顺序判断。
它必须是 ready，且从发送至发布连续获准。新请求未完成或无效时禁止回退到旧结果。
返回可发布编号的元组，按这些请求自身的发送顺序排列。输入只读，不接触正文。

提示：类似 Java LinkedHashMap，覆盖既有键后它的迭代位置会改变吗？
复盘：为什么收件时做过授权检查，发送回答之前还要再看一次？
"""

from .clarify import Option
from .inflight import HEALTH, NEW, OLD, RETRY, Request
from .scope_history import LOG, STATUS, WORKER

HOOK = "release_keys"


def solve(requests: tuple[Request, ...], states: dict[str, str], active: dict[Option, int]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-236")


def check():
    requests = (OLD, HEALTH, NEW, Request("w", WORKER, 3), RETRY)
    ready = {r.key: "ready" for r in requests}
    active = {STATUS: 1, LOG: 1, WORKER: 3}
    assert solve((), {}, {}) == ()
    assert solve(requests, ready, active) == ("status-1", "w", "log-3b")
    assert solve(requests, ready, {LOG: 3}) == ("log-3b",)
    assert solve(requests, ready, {LOG: 5, STATUS: 1}) == ("status-1",)
    assert solve(requests, ready, {}) == ()
    for state in ("pending", "invalid"):
        assert solve(requests, {**ready, RETRY.key: state}, active) == ("status-1", "w")
