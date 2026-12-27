"""LAB-137 · 给失败轨迹确定一个稳定的复现目标。

checks 只含已经执行的审核记录，按实际顺序给出。返回第一条 expected
与 actual 不同的完整 Check，全部相同返回 None。key 是原事件编号，
缩短轨迹后仍然不变。错误码不同也算失败，即使两个码都代表拒绝。
提示　类似 Go 表驱动测试，哪个子测试失败和它怎样失败都重要。
复盘　如果只判断是否有任意失败，缩减后还可能在调试同一个问题吗？
"""

from .trace_debug import Check

HOOK = "fingerprint"


def solve(checks: tuple[Check, ...]) -> Check | None:
    raise NotImplementedError("TODO LAB-137")


def check():
    passed = Check("x", "cause", "cause")
    reason = Check("z", "amount", "metric")
    leaked = Check("a", "refs", "ok")
    assert solve(()) is None
    assert solve((passed, Check("b", "ok", "ok"))) is None
    assert solve((passed, reason, leaked)) == reason
    assert solve((leaked, reason)) == leaked
    assert solve((Check("c", "ok", "refs"),)) == Check("c", "ok", "refs")
