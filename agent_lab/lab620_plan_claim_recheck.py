"""LAB-620 发现旧报告混用了多个时点，怎样安排成本最低的复核？

last 是最后一个回执序号，候选时点是 0 到 last 的整数。rows 是
一次性报告行流，每项为 (来源名, 有效窗口)。窗口是该行状态成立的
非空整数闭区间，位于候选范围内。None 表示从未成立。costs 给出
每个来源的一次复核成本，均为正整数。无需完成 LAB-619。

选一个候选时点，所有在该时点不成立的行都要复核。只要某来源
有一行需复核，就计一次成本，同来源多行不重复计费。先让总成本
最小，再让待复核行数最少，最后选最早时点。返回 (总成本, 时点,
待复核行号元组)。行号从 0 开始，按报告顺序列出，仅列不成立的
行。只提供复核计划，不修改原报告，也不推断真实归档时点。

N 行，目标期望时间 O(1+N log(N+1))，空间 O(N+1)，last 可达
10**15。提示　类比 Java 服务按数据源合并批量读取。什么时段可以
完全免去某个来源的费用？把来源费用和行数分开统计，考虑如何只在
窗口边界更新两者。复盘　若某来源有一行从未成立，其余行还能
影响最优时点吗？
"""

from collections.abc import Iterable

HOOK = "plan_claim_recheck"
Window = tuple[int, int] | None


def solve(
    last: int, rows: Iterable[tuple[str, Window]], costs: dict[str, int],
) -> tuple[int, int, tuple[int, ...]]:
    raise NotImplementedError("TODO LAB-620")


def check():
    costs = {"log": 3, "probe": 5, "clock": 2}

    def run(*rows, last=9):
        return solve(last, iter(rows), costs)

    assert run(last=0) == (0, 0, ())
    assert run(("log", None), ("log", None)) == (3, 0, (0, 1))
    assert run(("log", None), ("log", (4, 6))) == (3, 4, (0,))
    assert run(("log", (1, 3)), ("log", (3, 7)), ("probe", (2, 6))) == (0, 3, ())
    assert run(("log", (0, 2)), ("log", (0, 2)), ("probe", (3, 9))) == (3, 3, (0, 1))
    assert run(("log", (0, 2)), ("clock", (0, 2)), ("probe", (3, 9))) == (5, 0, (2,))
    assert run(("log", (3, 9)), ("clock", (3, 9)), ("probe", (0, 2))) == (5, 3, (2,))
    assert run(("log", (2, 3)), ("log", (6, 8))) == (3, 2, (1,))
    assert run(("log", (0, 4)), ("probe", (5, 9)), ("clock", (0, 5))) == (3, 5, (0,))
    end = 10**15
    assert run(("probe", (end, end)), ("clock", None), last=end) == (2, end, (1,))
