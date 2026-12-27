"""LAB-193 发生回退后，一次成功应该计入哪一组？

roster 已冻结，每个工单唯一，arm 为 old 或 new。按 (segment, arm) 统计按时成功率的
分子和分母。每个已分配工单都进入分母，只有截止时刻及之前的成功终态回执计入分子。
按分配组统计，即使实际执行的 served_by 不同。无工单的组不输出。
先忽略晚到回执。剩余回执乱序，完全重复只算一次。未知工单或同票不同终态记录
（任何字段不同）均抛 ValueError。输入只读。

提示：类比 SQL 左连接。以哪张表为起点才能看见从来没有回执的工单？
复盘：如果把回退后的成功转给旧组，会怎样改变对新策略的评价？
"""

from dataclasses import replace

from .rollout import Assignment, Count, Counts, FALLBACK, FIRST, LOG, ROSTER, Receipt

HOOK = "trial_counts"


def solve(roster: tuple[Assignment, ...], log: tuple[Receipt, ...], cutoff: int) -> Counts:
    raise NotImplementedError("TODO LAB-193")


def check():
    assert solve((), (), 1) == {}
    expected = {("easy", "old"): Count(1, 1), ("easy", "new"): Count(1, 2),
                ("hard", "old"): Count(0, 1)}
    assert solve(ROSTER, LOG[::-1], 10) == expected
    assert solve(ROSTER, LOG + (replace(FIRST, at=12),), 10) == expected
    assert solve(ROSTER, (replace(FALLBACK, success=False),), 10)["easy", "new"] == Count(0, 2)
    for extra in (replace(FIRST, ticket="x"), replace(FIRST, success=False),
                  replace(FIRST, at=9), replace(FIRST, served_by="new")):
        try:
            solve(ROSTER, LOG + (extra,), 10)
        except ValueError:
            continue
        raise AssertionError("无效终态回执未被拒绝")
