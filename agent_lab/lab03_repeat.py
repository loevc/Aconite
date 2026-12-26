"""LAB-03 · 拦截循环中的重复提议。

attempts 是已执行的工具名，包含失败尝试。若本次执行会让同名工具总次数超过 cap，
返回 True 表示拦截。cap 为非负整数。中间换过工具也不清零。
提示　类似 Go 中按 key 限流，先确认当前请求是否已经记账。
复盘　为什么每次调用都成功时，仍可能耗尽整个任务预算？
"""

HOOK = "repeat"


def solve(attempts: tuple[str, ...], tool: str, cap: int) -> bool:
    raise NotImplementedError("TODO LAB-03")


def check():
    assert solve((), "logs", 0) is True, "零配额"
    assert solve((), "logs", 1) is False, "首次"
    history = ("logs", "disk", "logs")
    assert solve(history, "logs", 2) is True, "交替调用"
    assert solve(history, "disk", 2) is False, "最后一次允许"
    assert solve(history, "logs", 1) is True, "已超限"
