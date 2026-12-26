"""LAB-79 · 模型超时后能否切换到备用模型？

仅 timeout 和 unavailable 两类错误允许切换，其他错误一律停止。visible 为真
表示已有部分内容展示给用户，为避免拼接不同模型的回复，此时也必须停止。
attempted 按实际调用顺序记录模型名，含本次失败。同一模型可能出现多次。
整个任务最多发出两次请求。fresh 是按剩余时间、可用预算和能力重新筛过的
有序名称元组。若允许切换，选其中第一个从未尝试的模型，否则返回 None。
没有合适模型时也返回 None。不要自行补充候选。
提示　类比 Go 的 HTTP 流式响应，考虑写出首段数据前后的重试差异。
复盘　为什么只检查日志里有没有完整响应，无法决定是否能无感切换？
"""

HOOK = "reroute"


def solve(error: str, visible: bool, attempted: tuple[str, ...],
          fresh: tuple[str, ...]) -> str | None:
    raise NotImplementedError("TODO LAB-79")


def check():
    ranked = ("old", "z", "a")
    first = ("old",)
    assert solve("timeout", False, first, ranked) == "z", "跳过失败模型，保持排名"
    assert solve("unavailable", False, first, ("a",)) == "a"
    assert solve("timeout", True, first, ranked) is None, "已展示部分输出"
    for error in ("denied", "invalid", "unknown"):
        assert solve(error, False, first, ranked) is None, "不可重试的错误"
    assert solve("timeout", False, first * 2, ranked) is None, "预算按调用次数计算"
    assert solve("timeout", False, first, first) is None
    assert solve("timeout", False, first, ()) is None
