"""LAB-436 游标从 6 推进到 10，再恢复到 6，旧计划还能提交吗？

单条不可变日志流的当前状态为 (epoch, cursor, seen)。epoch 是独立于
快照的非负恢复代号，cursor 是连续应用的末位置。seen 将消息标识映射
到原始闭区间，所有区间均已完整应用。回退后若仍保留跨界回执，重投时
可能误判为重复，漏掉回退点之后的工具观察。输入类型可信。

返回 (状态, 代号, 游标, 登记表)。expected 是请求发起时读到的代号。
1. 任何请求都先核对 expected，不等于当前代号返回 fenced。
2. target 为 None 表示消费计划申请提交，同代返回 allow，实际提交由
   LAB-435 负责。将检查和提交视为同一临界区，allow 不能留到下次用。
3. 整数 target 表示恢复到指定位置，超出 [0, cursor] 返回 invalid。
   合法恢复返回 restored，当前代号加一，即使游标没变也一样。游标设为
   target，只保留完整落在恢复前缀内的回执。跨界回执整条移除，不能截短。
只有 restored 改变状态。不得修改输入或展开区间。

提示　类比 Java 的 AtomicStampedReference。区分消息版本、恢复代号和
游标位置。复盘　多个相互依赖的流一起恢复时，逐流提交会暴露什么状态？
"""

HOOK = "fence_replay_restore"
Receipts = dict[tuple[str, int, int], tuple[int, int]]


def solve(epoch: int, cursor: int, seen: Receipts, expected: int,
          target: int | None) -> tuple[str, int, int, Receipts]:
    raise NotImplementedError("TODO LAB-436")


def check():
    a, b, c = ("A", 3, 0), ("B", 4, 0), ("B", 4, 1)
    end = 10**15
    seen = {a: (1, 6), b: (5, 9), c: (10, end)}
    before = seen.copy()
    assert solve(4, end, seen, 4, None) == ("allow", 4, end, before)
    assert solve(4, end, seen, 3, None) == ("fenced", 4, end, before)
    assert solve(4, end, seen, 5, None) == ("fenced", 4, end, before)
    assert solve(4, end, seen, 5, -1) == ("fenced", 4, end, before)
    for target in (-1, end + 1):
        assert solve(4, end, seen, 4, target) == ("invalid", 4, end, before)
    assert solve(4, end, seen, 4, end) == ("restored", 5, end, before)
    restored = solve(4, end, seen, 4, 6)
    assert restored == ("restored", 5, 6, {a: (1, 6)})
    assert solve(*restored[1:], 4, 6) == ("fenced", 5, 6, {a: (1, 6)})
    assert solve(*restored[1:], 5, 0) == ("restored", 6, 0, {})
    assert seen == before
