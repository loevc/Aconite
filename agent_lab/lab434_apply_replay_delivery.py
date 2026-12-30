"""LAB-434 消费者提交后丢失确认，换个消息编号就能重新执行吗？

只考虑同一任务、同一条不可变日志流。cursor 是已连续应用的末位置，
初始为 0。seen 把已消费的消息标识映射到原始闭区间 (lo, hi)，
标识沿用 LAB-433。输入可信，1 <= lo <= hi。区间可重叠，消息可乱序。
重复计入工具观察会让 Agent 高估证据，跳过缺口则可能遗漏失败原因。

返回 (状态, 新游标, 新登记表, 本次实际应用区间或 None)。
先核对已登记标识。原区间相同返回 duplicate，不同返回 conflict。
未登记且首位置超过 cursor + 1 时返回 gap，留待重投。以上三种状态
不改变游标或登记表，也不应用任何位置。
其余情况登记原区间。全段已覆盖时返回 covered，无需应用，游标不变。
否则返回 applied，只应用尚未覆盖的连续后缀，推进到 hi。

不得修改输入或逐位置枚举。提示　类比 Go 的 sql.Tx，把消费记录和
进度视作一次提交。想一想为何不能只保存裁剪后的区间。
复盘　如果两个消费者同时读到旧游标，提交时还需要检查什么？
"""

HOOK = "apply_replay_delivery"
Message = tuple[str, int, int]
Span = tuple[int, int]
Receipts = dict[Message, Span]


def solve(cursor: int, seen: Receipts, message: Message,
          span: Span) -> tuple[str, int, Receipts, Span | None]:
    raise NotImplementedError("TODO LAB-434")


def check():
    a, b, c = ("A", 8, 0), ("A", 8, 1), ("B", 9, 0)
    seen = {a: (1, 4)}
    updated = {**seen, b: (3, 6)}
    assert solve(0, {}, a, (1, 4)) == ("applied", 4, seen, (1, 4))
    assert solve(4, seen, c, (6, 7)) == ("gap", 4, seen, None)
    assert solve(4, seen, b, (3, 6)) == ("applied", 6, updated, (5, 6))
    assert solve(6, updated, b, (3, 6)) == ("duplicate", 6, updated, None)
    assert solve(6, updated, b, (5, 6)) == ("conflict", 6, updated, None)
    assert solve(6, updated, b, (8, 9)) == ("conflict", 6, updated, None)
    assert solve(6, updated, c, (2, 6)) == ("covered", 6, {**updated, c: (2, 6)}, None)
    end = 10**15
    assert solve(6, updated, c, (7, end)) == ("applied", end, {**updated, c: (7, end)}, (7, end))
    assert seen == {a: (1, 4)} and updated == {a: (1, 4), b: (3, 6)}
