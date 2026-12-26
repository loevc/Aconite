"""LAB-75 · 对话预算耗尽后也不能猜测用户要查哪个目标。

count 为候选数量，field 为可区分候选的追问字段或 None，remaining 是剩余
提问次数。两个计数均非负。空候选返回 conflict，唯一候选返回 execute。
多个候选时只有字段可用且还有预算才能返回 ask，否则返回 stop。
执行不耗提问预算。用户取消由运行时提前终止，不会再请求决策。
提示　把它想成 Java 状态机，分别测试每条终止路径以及最后一次回答的边界。
复盘　如果用户一直重复模糊回答，哪一项约束保证循环会结束？
"""

HOOK = "clarify"


def solve(count: int, field: str | None, remaining: int) -> str:
    raise NotImplementedError("TODO LAB-75")


def check():
    assert solve(0, None, 0) == "conflict"
    assert solve(0, None, 2) == "conflict"
    assert solve(1, None, 0) == "execute", "预算只限制提问"
    assert solve(1, None, 3) == "execute"
    assert solve(3, "service", 1) == "ask"
    assert solve(2, "tool", 0) == "stop"
    assert solve(2, None, 2) == "stop"
