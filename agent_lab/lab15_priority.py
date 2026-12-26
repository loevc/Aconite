"""LAB-15 · 决策步数有限时，选一条最有价值的证据。

ready 是当前就绪的非空工具名元组，名称唯一。每个工具恰好花费一个决策步。
scores 是本工单提供的非负整数分值表，未列出的工具按零分算。只在就绪工具中挑
最高分者并返回工具名。平分时取 ready 中靠前的。不要改变输入或使用工具名推断分值。
提示　类比优先队列，先决定候选集再选择排序键。
复盘　如果低分节点能解锁关键证据，这种局部策略一定最优吗？
"""

HOOK = "priority"


def solve(ready: tuple[str, ...], scores: dict[str, int]) -> str:
    raise NotImplementedError("TODO LAB-15")


def check():
    scores = {"disk": 3, "logs": 8, "restart": 100, "cpu": 8}
    original = scores.copy()
    assert solve(("disk", "logs"), scores) == "logs", "忽略未就绪工具"
    assert solve(("disk", "logs", "cpu"), scores) == "logs", "稳定平分"
    assert solve(("cpu", "logs"), scores) == "cpu", "改变顺序"
    assert solve(("z", "a"), {}) == "z", "未知分值"
    assert solve(("z", "disk"), scores) == "disk", "缺失分值"
    assert solve(("disk",), scores) == "disk", "唯一候选"
    assert scores == original, "不得修改分值表"
