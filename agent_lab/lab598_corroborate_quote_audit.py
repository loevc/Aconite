"""LAB-598 最多一个审计来源不可靠，哪些成功记录仍有证据支持？

同一任务的 reports 是一次性流，每项 (来源名, 成功记录)。
成功记录为 (尝试号, 旧版本, (幂等键, 下标), 动作, 回执)，
回执为 (下标, 增量或无解 None) 或 None。字段格式可信。
同一来源可以乱序、缺报或重投。可靠来源的记录合在一起时，
同一尝试号或同一旧版本都只能对应一条完整记录。允许完全重复。

考虑所有可能解释，每种解释可排除零个或一个来源的全部记录，
剩余记录必须满足上述两条唯一性约束。被排除的来源可以混报
真伪记录。不同版本共用同一个故障来源假设。无需完成 LAB-597。

返回每种可行解释的剩余记录中都出现的成功记录，去重后按旧版本
升序组成元组。没有共同证据返回 ()，没有可行解释抛 ValueError。
只核验输入记录，不推测缺失版本。M 条输入，目标时间
O(M log(M+1))，空间 O(M)。禁止为每个来源重扫全量记录。

提示　类比 Go 服务聚合副本日志时按来源去重。发现第一对冲突
时，哪些来源还可能单独解释它？若始终没有冲突，单一来源的
重复投递能否证明该条记录可靠？
复盘　为何另一版本上的矛盾能改变本次超时提交的证据强度？
"""

from collections.abc import Iterable

HOOK = "corroborate_quote_audit"
Attempt = tuple[str, int, tuple[str, int], str, tuple[int, int | None] | None]


def solve(reports: Iterable[tuple[str, Attempt]]) -> tuple[Attempt, ...]:
    raise NotImplementedError("TODO LAB-598")


def check():
    a = ("a", 8, ("job-7", 4), "append", (4, None))
    b = ("b", *a[1:])
    c = ("c", 10**15, ("job-8", 3), "retry", None)
    d = ("d", *c[1:])
    moved = ("a", 9, *a[2:])

    def run(rows, expected):
        assert solve(iter(rows)) == expected

    run((), ())
    run((("x", a), ("x", a)), ())
    run((("x", c), ("y", a), ("x", a), ("z", c)), (a, c))
    run((("x", a), ("y", b), ("z", c)), (c,))
    run((("x", a), ("y", b), ("y", d), ("z", c)), (a, c))
    run((("x", a), ("y", moved), ("y", b), ("x", c)), ())
    run((("x", a), ("x", moved), ("y", c)), (c,))
    run((("x", a), ("y", b), ("z", a)), (a,))

    for rows in ((("x", a), ("y", b), ("z", c), ("w", d)),
                 (("x", a), ("x", b), ("y", c), ("y", d))):
        try:
            solve(iter(rows))
        except ValueError:
            continue
        raise AssertionError("单个故障来源无法解释全部冲突")
