"""LAB-41 · 留出生成预算，再按完整工具回合裁剪上下文。

costs 是从旧到新各回合的正整数费用，每项已包括提议及其全部工具回复。
fixed 是不可裁剪的系统与用户消息开销，reserve 为本次输出预留。三项预算均非负。
在总计不超过 limit 时保留最长连续后缀，返回首个保留回合的下标。
没有历史时返回 0。若固定开销加预留已超额，或有历史但最新回合都放不下，
抛 ValueError。禁止跳过较贵的中间回合，禁止只保留某一条回复。
提示　想象从最新日志向前翻页，每个回合是一个不可拆分的事务。
复盘　如果总在最后一轮遇到超大日志，怎样在工具执行层限制或摘要化输出？
"""

HOOK = "trim"


def solve(costs: tuple[int, ...], fixed: int, reserve: int, limit: int) -> int:
    raise NotImplementedError("TODO LAB-41")


def check():
    assert solve((), 3, 2, 5) == 0, "恰好容纳固定部分"
    assert solve((2, 3, 4), 3, 2, 14) == 0, "完整历史"
    assert solve((2, 3, 4), 3, 2, 12) == 1, "恰好两轮"
    assert solve((1, 8, 2), 3, 2, 9) == 2, "不能跳过中间回合"
    assert solve((3, 3, 3), 1, 5, 10) == 2, "预留生成预算"
    for costs, limit in (((), 4), ((1, 10), 14), ((1,), 5)):
        try:
            solve(costs, 3, 2, limit)
        except ValueError:
            continue
        raise AssertionError("必要上下文超出预算")
