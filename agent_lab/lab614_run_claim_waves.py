"""LAB-614 一条网络探测复核失败，哪些诊断还可以继续？

rows 是一次性报告行流，每行 (原始编号, 前置行号元组)。行号从 0
开始，原始编号唯一。waves 是合法的复核计划，每批为原始编号元组，
每个待复核编号只出现一次。前置要么不在计划中（已确认），要么在
更早批次。无需完成 LAB-613。只调用传入的本地模拟函数。

逐批按计划顺序剔除前置失败或被跳过的任务，保留余下任务的顺序。
每个非空余批只调用一次 review(编号元组)，不要补位、重排或重试。
它返回一次性乱序回执流，每项为 (原始编号, 是否通过)。编号为整数，
每个送审编号必须恰有一条回执，结果必须是 bool。重复、遗漏、额外
编号或非法结果都要抛 ValueError，禁止再调用后续批次。回执合法时，
False 只阻断依赖该任务的分支。整批核对完成后才能推进下一批。

按原计划展平顺序返回 (原始编号, 状态) 元组组成的元组。状态为
"passed"、"failed" 或 "skipped"，不列入已确认且无需复核的行。
输入总长度 N，除回调本身外目标期望时间和空间 O(N+1)。
提示　类比 Go 批量 RPC，回执顺序不代表请求顺序。用什么集合
区分尚待返回的编号和已经收到结果的编号？
复盘　若同一条成功回执重复两次，为什么只核对条数不够？
"""

from collections.abc import Callable, Iterable

HOOK = "run_claim_waves"
Ids = tuple[int, ...]
Row = tuple[int, Ids]
Review = Callable[[Ids], Iterable[tuple[int, bool]]]


def solve(
    rows: Iterable[Row], waves: tuple[Ids, ...], review: Review,
) -> tuple[tuple[int, str], ...]:
    raise NotImplementedError("TODO LAB-614")


def check():
    rows = ((2, (2,)), (4, (3,)), (7, (5,)), (9, ()), (11, (0, 1)), (20, ()))
    waves = ((7, 9), (2, 4), (11,))
    calls = []

    def review(ids):
        calls.append(ids)
        return ((i, i != 7) for i in reversed(ids))

    assert solve(iter(rows), (), review) == ()
    assert solve(iter(rows), waves, review) == (
        (7, "failed"), (9, "passed"), (2, "skipped"), (4, "passed"), (11, "skipped"))
    assert calls == [(7, 9), (4,)]
    calls.clear()
    assert solve(iter(rows), ((7,), (2,), (9,), (4,), (11,)), review)[-1] == (11, "skipped")
    assert calls == [(7,), (9,), (4,)]
    assert solve(iter(rows), waves, lambda ids: ((i, True) for i in ids)) == tuple(
        (i, "passed") for i in (7, 9, 2, 4, 11))

    def malformed(ids):
        calls.append(ids)
        return iter(receipts)

    for receipts in (((7, True),), ((7, True), (7, True)), ((7, True), (2, False)),
                     ((7, 1), (9, True)), ((7, True), (9, True), (20, True))):
        calls.clear()
        try:
            solve(iter(rows), waves, malformed)
        except ValueError:
            assert calls == [(7, 9)]
        else:
            raise AssertionError("回执不合法时必须停在首批")
