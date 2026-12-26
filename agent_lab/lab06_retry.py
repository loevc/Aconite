"""LAB-06 · 一次暂时性故障该不该再试？

只对 timeout 和 busy 考虑重试。used 是该工具包含本次失败的已尝试次数，至少 1。
cap 是非负的总尝试上限。仍有余量且错误可恢复时返回 True，其他返回 False。
提示　类比 Java 客户端的 RetryPolicy。这里返回 True 会重新决策，仍需通过授权。
复盘　如果是写操作，超时是否足以证明上次没有生效？
"""

HOOK = "retry"


def solve(error: str, used: int, cap: int) -> bool:
    raise NotImplementedError("TODO LAB-06")


def check():
    for error in ("timeout", "busy"):
        assert solve(error, 1, 2) is True, error
        assert solve(error, 2, 2) is False, "次数用完"
        assert solve(error, 2, 1) is False, "上限下调"
        assert solve(error, 1, 0) is False, "无配额"
    for error in ("denied", "invalid", "", "TIMEOUT"):
        assert solve(error, 1, 5) is False, error
