"""LAB-426 并行回放中有任务重试，何时可以提交整轮进度？

start 为各流轮初位置。spans 是已核验的非空单轮计划，每条参与流仅有
一段 (流名, 首位置, 末位置)，从轮初位置加一开始，区间两端都包含。
attempts 给出每条参与流当前的尝试编号。receipts 来自同轮，记录
(流名, 尝试编号, 已完成首位置, 已完成末位置)，可能乱序、重复或重叠。

返回 (状态, 全部流的可见位置新字典)，不得修改输入。按以下优先级判断。
1. 未计划的流或比当前更新的尝试返回 "invalid"。参与流的旧尝试整条
   忽略。当前尝试的区间逆序或越出计划也返回 "invalid"，不能裁剪。
2. 任一计划段还有位置未被当前尝试的回执覆盖，返回 "wait"。
3. 全部覆盖返回 "sealed"，所有参与流一起推进到计划末位置。
前两种状态均保留完整轮初位置，未参与的流始终不变。即使已收到足够的
成功回执也要检查完整批次。位置可达 10**15，禁止展开区间。

提示　类比 Go 协程重试后旧任务仍可能返回。先核实回执归属，再考虑
如何证明连续覆盖。本题独立于 LAB-425。复盘时解释为何取最大末位置
或者直接相加各段长度都可能让下一轮提前开始。
"""

HOOK = "seal_replay_round"


def solve(start: dict[str, int], spans: tuple[tuple[str, int, int], ...],
          attempts: dict[str, int], receipts: tuple[tuple[str, int, int, int], ...]
          ) -> tuple[str, dict[str, int]]:
    raise NotImplementedError("TODO LAB-426")


def check():
    n = 10**15
    start = {"a": 1, "b": 0, "idle": 9}
    spans = (("a", 2, n), ("b", 1, 1))
    attempts = {"a": 3, "b": 1}
    left, right = ("a", 3, 2, 5), ("a", 3, 7, n)
    b = ("b", 1, 1, 1)
    gap = (right, b, left, left, ("a", 2, 1, n))
    full = (*gap, ("a", 3, 5, 6))
    for rows in ((), gap, (left, right, ("a", 3, 6, 6))):
        status, positions = solve(start, spans, attempts, rows)
        assert status == "wait" and positions == start and positions is not start
    for rows in (full, full[::-1], (("a", 3, 2, n), b)):
        assert solve(start, spans, attempts, rows) == ("sealed", {"a": n, "b": 1, "idle": 9})
    for bad in (("a", 4, 2, 2), ("idle", 1, 10, 10), ("a", 3, 1, n),
                ("b", 1, 1, 2), ("a", 3, 4, 3)):
        for rows in ((bad,), (*full, bad)):
            assert solve(start, spans, attempts, rows) == ("invalid", start)
    assert start == {"a": 1, "b": 0, "idle": 9} and attempts == {"a": 3, "b": 1}
