"""LAB-234 在途工具请求该继续等待、取消还是丢弃回包？

requests 按发送顺序排列，key 唯一，sent 是发送轮次，所有请求均在当时合法发出。
active 给出当前连续授权起点。cancelled 是已发过取消通知的请求编号，可能包含旧任务项。
已通知的请求归入 drain，只接收并丢弃回包。其余请求中，来源仍获准且发送时已处于
当前连续授权期间的归入 keep，剩下的归入 cancel，等待运行时首次发送取消通知。
每组返回请求编号元组，保持原顺序。不修改输入，不实际发送通知。

提示：类比 Go context 取消后，工作协程仍可能向通道发送结果。
复盘：同一工具的新旧请求同时在途时，用工具名作为取消键有什么问题？
"""

from .clarify import Option
from .inflight import Actions, HEALTH, NEW, OLD, Request
from .scope_history import LOG, STATUS, WORKER

HOOK = "flight_actions"


def solve(requests: tuple[Request, ...], active: dict[Option, int], cancelled: frozenset[str]) -> Actions:
    raise NotImplementedError("TODO LAB-234")


def check():
    pending = (OLD, HEALTH, NEW, Request("w", WORKER, 1))
    active = {LOG: 3, STATUS: 1}
    assert solve((), {}, frozenset()) == Actions((), (), ())
    assert solve(pending, active, frozenset()) == Actions(("status-1", "log-3"), ("log-1", "w"), ())
    assert solve(pending, active, frozenset(("log-1", "status-1", "gone"))) == Actions(
        ("log-3",), ("w",), ("log-1", "status-1"))
    assert solve((OLD, NEW), {LOG: 1}, frozenset()) == Actions(("log-1", "log-3"), (), ())
    assert solve((OLD,), {}, frozenset(("log-1",))) == Actions((), (), ("log-1",))
