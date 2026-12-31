"""LAB-599 不知道哪位执行者成功，能否确定自己的提交失败？

attempt 是可信的已发送请求 (尝试号, 旧版本, (幂等键, 下标),
动作, 回执)，回执为 (下标, 增量或无解 None) 或 None。一次性
流 reports 每项为 (来源名, 成功记录)，记录格式同 attempt。
同一任务的来源可以缺报、乱序和重复投递。无需完成 LAB-598。

一个解释选择不排除来源，或排除一个出现过的来源的全部记录。
保留的成功记录中，每个旧版本和每个尝试号各自只能对应一条
完整记录，完全相同的重复允许。与 attempt 同尝试号的记录必须
与它完全相同。attempt 本身只约束尝试号，不能证明已成功。
违反任一约束的解释不可行。必须同时考虑所有版本。

每个可行解释中，若目标旧版本的赢家是 attempt，记 committed，
是其他尝试记 rejected，缺少该版本记 unknown。返回
(结论, (committed 数, rejected 数, unknown 数))。按排除选择
计数，即使剩余记录去重后相同也分别计。只有全部可行解释都
证明成功或都证明失败时才给相应结论，其他情况一律 "unknown"。
没有可行解释抛 ValueError。M 条输入，期望时间和空间 O(M+1)。

提示　类比 Go 审计服务，先定位一对矛盾记录，缩小需复核的
来源范围。若没有矛盾，考虑撤去哪一个来源才可能失去赢家记录。
复盘　为什么解释数量不能当作置信概率？为什么先求共同记录
再判断提交结果可能丢失信息？
"""

from collections.abc import Iterable

HOOK = "infer_quote_outcome"
Attempt = tuple[str, int, tuple[str, int], str, tuple[int, int | None] | None]


def solve(
    attempt: Attempt, reports: Iterable[tuple[str, Attempt]],
) -> tuple[str, tuple[int, int, int]]:
    raise NotImplementedError("TODO LAB-599")


def check():
    a = ("a", 8, ("job-7", 4), "append", (4, None))
    b, c = ("b", *a[1:]), ("c", *a[1:])
    d = ("d", 9, ("job-8", 3), "retry", None)
    fake = ("a", 8, a[2], "clear", None)

    def run(rows, verdict, counts):
        assert solve(a, iter(rows)) == (verdict, counts)

    run((), "unknown", (0, 0, 1))
    run((("x", a), ("x", a), ("z", d)), "unknown", (2, 0, 1))
    run((("x", a), ("y", a)), "committed", (3, 0, 0))
    run((("x", b), ("y", c)), "rejected", (0, 2, 0))
    run((("x", a), ("y", b)), "unknown", (1, 1, 0))
    run((("x", fake), ("y", b)), "rejected", (0, 1, 0))
    run((("x", fake), ("x", a)), "unknown", (0, 0, 1))
    run((("x", a), ("y", b), ("y", d), ("z", ("e", *d[1:]))), "committed", (1, 0, 0))
    run(((str(i), b) for i in range(1000)), "rejected", (0, 1001, 0))
    try:
        solve(a, iter((("x", fake), ("y", fake))))
    except ValueError:
        return
    raise AssertionError("两个来源都复用了可信尝试号，排除一个仍不足")
