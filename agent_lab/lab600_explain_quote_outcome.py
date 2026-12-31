"""LAB-600 Agent 要说明一次超时提交的结果，最少需引用哪几条审计记录？

attempt 是可信的已发送请求。reports 是一次性流，每项为
(来源名, 成功记录)。成功记录和请求均为 (尝试号, 旧版本,
(幂等键, 下标), 动作, 回执)。最多一个来源不可靠，允许重复投递。
按输入顺序给每行编号，从 0 开始。相同内容的行也有各自编号。

可信回调 infer(attempt, 记录迭代器) 依次考虑不排除来源和排除
任一来源全部记录。剩余记录必须满足尝试号、旧版本各自唯一，
完全重复允许。与请求同尝试号的记录必须与请求一致。所有可行
解释都证明目标成功返回 committed，都证明其他尝试占用目标版本
返回 rejected，其他情况返回 unknown。回调实际返回 (结论,
三类解释数元组)，无可行解释抛 ValueError。单练自带内存回调。

第一步必须用完整输入调用 infer，异常原样传播。结论为 unknown
时立即返回 ("unknown", None)，禁止挑选部分证据给出确定结论。
否则返回 (完整结论, 引用行号升序元组)。只保留所引行重新调用
infer，必须仍得到相同结论，解释数可以变化。先最小化行数，
再取字典序最小的行号元组。禁止输出原始载荷。无需完成 LAB-599。

N<=20。每次调用按原顺序传入所选行，不重复核验相同行号组合。
除首次全量核验外，只允许核验 1 到 3 行的组合。提示　分析直接
报告目标版本赢家的来源数。若只有一个来源，试着排除它，剩余
记录中哪一对矛盾或哪一条违规能证明这种排除不可行？类比 Java
审计日志的最小披露原则。复盘　逐条删除到无法再删能保证最短吗？
"""

from collections.abc import Callable, Iterable, Iterator

HOOK = "explain_quote_outcome"
Attempt = tuple[str, int, tuple[str, int], str, tuple[int, int | None] | None]
Report = tuple[str, Attempt]
Inference = tuple[str, tuple[int, int, int]]


def solve(
    attempt: Attempt, reports: Iterable[Report], infer: Callable[[Attempt, Iterator[Report]], Inference],
) -> tuple[str, tuple[int, ...] | None]:
    raise NotImplementedError("TODO LAB-600")


def check():
    a = ("a", 8, ("job-7", 4), "append", (4, None))
    b = ("b", *a[1:])
    c = ("c", 9, ("job-8", 3), "retry", None)
    d = ("d", *c[1:])
    rows = (("x", a), ("y", c), ("z", d), ("w", a), ("v", a))

    def run(data, verdict, ids, proofs):
        seen = set()

        def infer(target, stream):
            assert target == a and iter(stream) is stream
            subset = tuple(stream)
            indices = tuple(data.index(row) for row in subset)
            assert indices == tuple(sorted(set(indices))) and indices not in seen
            if not seen:
                assert subset == data
            else:
                assert verdict != "unknown" and 1 <= len(indices) <= 3
            seen.add(indices)
            if verdict == "rejected":
                return ("rejected", (0, 2, 0)) if len(indices) == 2 else ("unknown", (0, 1, 1))
            conflict_pair = {1, 2} <= set(indices)
            total = 2 if conflict_pair else len(indices) + 1
            if any(set(p) <= set(indices) for p in proofs):
                return "committed", (total, 0, 0)
            hits = len(set(indices) & {0, 3, 4})
            return "unknown", (total - 1, 0, 1) if hits else (0, 0, total)

        assert solve(a, iter(data), infer) == (verdict, ids)
        assert seen and (ids is None or ids in seen)

    run((), "unknown", None, ())
    run(rows[:1], "unknown", None, ())
    run(rows[:3], "committed", (0, 1, 2), ((0, 1, 2),))
    run(rows, "committed", (0, 3), ((0, 3), (0, 4), (3, 4), (0, 1, 2), (1, 2, 3), (1, 2, 4)))
    run((("x", b), ("y", ("e", *b[1:]))), "rejected", (0, 1), ((0, 1),))

    error = ValueError("审计无可行解释")

    def conflict(target, stream):
        raise error

    try:
        solve(a, iter((("x", a), ("y", b), ("z", ("e", *b[1:])))), conflict)
    except ValueError as exc:
        assert exc is error
    else:
        raise AssertionError("不能从矛盾的全量审计中挑选证据")
