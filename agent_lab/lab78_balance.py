"""LAB-78 · 模型超时没有账单时，不能直接把额度全部退回。

reservations 按请求 ID 保存预留上限。receipts 是乱序的最终费用回执 (ID, 点数)。
有回执时只计实际费用 spent，释放该请求的剩余预留。没有回执时全额计入 held。
available 是总预算扣除这两项后的余额。重复相同回执只计一次，零点也算已结算。
同一 ID 费用冲突、未知 ID、实际费用超出该笔预留、可用额度为负均抛 ValueError。
金额均为非负整数。允许释放后复用额度，历史预留上限之和可以超过总预算。
提示　类比支付预授权。以请求 ID 对账，不能根据金额对不同请求去重。
复盘　如果没有最终费用回执，超时重试会如何影响可用预算？
"""

from .routing import Balance

HOOK = "balance"


def solve(budget: int, reservations: dict[str, int],
          receipts: tuple[tuple[str, int], ...]) -> Balance:
    raise NotImplementedError("TODO LAB-78")


def check():
    holds = {"a": 8, "b": 5, "c": 3}
    assert solve(20, holds, ()) == Balance(0, 16, 4)
    assert solve(12, holds, (("b", 0), ("a", 4), ("a", 4))) == Balance(4, 3, 5)
    assert solve(10, holds, (("b", 3), ("c", 3), ("a", 4))) == Balance(10, 0, 0)
    assert solve(0, {}, ()) == Balance(0, 0, 0)
    assert holds == {"a": 8, "b": 5, "c": 3}
    for budget, bills in ((15, ()), (20, (("x", 0),)), (20, (("b", 6),)),
                          (20, (("a", 1), ("a", 2)))):
        try:
            solve(budget, holds, bills)
        except ValueError:
            continue
        raise AssertionError("对账异常不能静默通过")
