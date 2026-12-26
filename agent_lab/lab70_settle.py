"""LAB-70 · 迟到成功不能让故障工具提前恢复，迟到失败也不能重开熔断。

每个探测有全局唯一的非空 key。只有与当前 probe 匹配，且回调到达时
now 严格早于 expires 才能更新状态。其余回调一律返回原快照，不清理过期名额。
有效成功恢复健康，有效失败则从回调时间起重新冷却 cooldown 秒。
两种有效更新都清空探测和租约。cooldown 为正整数，输入快照合法。
提示　类比 Go 后端用版本号做条件更新，同一请求的重复回调不应重复延长冷却期。
复盘　如果每次探测都复用同一个 key，旧响应会在什么时刻被误认成新响应？
"""

from .breaker import Circuit

HOOK = "settle"


def solve(state: Circuit, key: str, ok: bool, now: int, cooldown: int) -> Circuit:
    raise NotImplementedError("TODO LAB-70")


def check():
    state = Circuit(8, "new", 12)
    assert solve(state, "old", True, 10, 4) == state
    assert solve(state, "old", False, 10, 4) == state
    assert solve(state, "new", True, 12, 4) == state, "到期瞬间"
    assert solve(state, "new", False, 14, 4) == state
    assert solve(state, "new", True, 11, 4) == Circuit()
    failed = solve(state, "new", False, 11, 4)
    assert failed == Circuit(15), "从收到失败结果时开始冷却"
    assert solve(failed, "new", False, 12, 4) == failed
    assert solve(Circuit(), "new", False, 12, 4) == Circuit()
