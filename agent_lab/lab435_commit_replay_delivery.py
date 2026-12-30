"""LAB-435 两个消费者同时读取游标 6，谁能提交自己的计划？

同一任务的不可变日志流只有一个连续游标 cursor，且不会回退。seen 保存
消息标识到原始闭区间的映射。两者都是提交瞬间的最新值。plan 是消费者
根据旧快照计算的写入计划 (消息标识, 原始区间, 待应用后缀或 None)。
后缀来自 LAB-434 的 applied，None 来自 covered。输入可信，尚无实际写入。
若直接用旧快照覆盖当前值，会丢掉并发登记的回执或重复计入工具观察。

模拟一次原子提交，返回 (状态, 新游标, 新登记表, 获准应用的区间或 None)。
1. 当前已登记该标识，原区间相同返回 duplicate，不同返回 conflict。
2. 未登记且计划有后缀，只有后缀首位置紧接当前游标才能提交。否则返回
   retry，交给调用方重算，即使当前已经覆盖整个后缀也不能擅改计划。
3. 未登记且计划无后缀，可直接合并登记，游标前进不影响原来的覆盖判断。
4. 成功统一返回 committed，在最新表中追加原区间。有后缀时授权该后缀并
   推进到末位置，否则游标不变。其他状态保持原状态数据且不授权任何区间。

不得修改输入或展开区间。提示　类比 Java 乐观锁，分别考虑消息唯一键
和游标的更新条件。复盘　若允许恢复到历史游标，如何识别恢复前的旧计划？
"""

HOOK = "commit_replay_delivery"
Message = tuple[str, int, int]
Span = tuple[int, int]
Receipts = dict[Message, Span]
Plan = tuple[Message, Span, Span | None]


def solve(cursor: int, seen: Receipts, plan: Plan) -> tuple[str, int, Receipts, Span | None]:
    raise NotImplementedError("TODO LAB-435")


def check():
    a, b, c = ("A", 8, 0), ("B", 9, 0), ("A", 8, 1)
    seen = {a: (7, 8)}
    old = (b, (6, 10), (7, 10))
    assert solve(0, {}, (c, (1, 1), (1, 1))) == ("committed", 1, {c: (1, 1)}, (1, 1))
    assert solve(8, seen, old) == ("retry", 8, seen, None)
    assert solve(10, seen, old) == ("retry", 10, seen, None)
    assert solve(8, seen, (a, (7, 8), (7, 8))) == ("duplicate", 8, seen, None)
    assert solve(8, seen, (a, (6, 8), (7, 8))) == ("conflict", 8, seen, None)
    assert solve(8, seen, (a, (7, 8), None)) == ("duplicate", 8, seen, None)
    merged = {**seen, c: (2, 3)}
    assert solve(8, seen, (c, (2, 3), None)) == ("committed", 8, merged, None)
    end = 10**15
    assert solve(8, merged, (b, (6, end), (9, end))) == (
        "committed", end, {**merged, b: (6, end)}, (9, end))
    assert seen == {a: (7, 8)} and merged == {a: (7, 8), c: (2, 3)}
