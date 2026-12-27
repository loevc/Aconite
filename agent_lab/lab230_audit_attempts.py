"""LAB-230 单执行器重启时，账本与游标能否同时成立？

start 是本轮开始位置，position 是最新存档，total 是候选总数。三个值和 limit 均为
非负整数。records 按扣费时间排列，每项为 (非空字符串 token, 非负整数候选序号)。
单执行器每次只能预扣当前位置。随后可能中断而停在原地，也可能保存成功前进一格。
保存后才能发起下一次尝试。禁止对末尾位置扣费。没有其他进程修改游标。

若上述历史不可能产生当前存档、token 重复、记录数超过 limit 或位置越界，返回
conflict。否则已到末尾返回 done，其次费用耗尽返回 pause，尚有余额返回 retry。
要求线性时间，无须枚举所有中断组合。输入只读。

提示：类比 Java 中顺序消费的事件流。下一条预扣能证明上一条是否保存成功吗？
复盘：若改为两个执行器并行，哪些判断将不再成立？
"""

HOOK = "audit_attempts"


def solve(start: int, position: int, total: int, records: tuple[tuple[str, int], ...], limit: int) -> str:
    raise NotImplementedError("TODO LAB-230")


def check():
    twice = (("a", 2), ("b", 2))
    assert solve(2, 2, 6, (), 0) == "pause"
    assert solve(2, 2, 6, (), 1) == "retry"
    assert solve(0, 0, 0, (), 0) == "done"
    assert solve(2, 2, 6, twice, 2) == "pause"
    assert solve(2, 3, 6, twice, 3) == "retry"
    assert solve(2, 4, 4, twice + (("c", 3),), 3) == "done"
    for pos, records in (
        (1, ()), (3, ()), (7, ()), (4, twice), (3, (("a", 3),)),
        (3, (("a", 2), ("a", 2))), (5, (("a", 2), ("b", 4))),
        (3, (("a", 2), ("b", 3), ("c", 2))), (2, (("a", 2), ("b", 3))),
    ):
        assert solve(2, pos, 6, records, 4) == "conflict", (pos, records)
    assert solve(2, 3, 3, twice, 1) == "conflict"
    assert solve(2, 3, 3, (("a", 2), ("b", 3)), 2) == "conflict"
