"""LAB-616 收到补充复核的通过回执后，哪些跳过项刚刚可以送审？

rows 是 (原始编号, 前置行号元组) 流，行号从 0 开始，原始编号
唯一，引用合法、无环且组内无重复。results 是按原计划顺序给出的
有效 (原始编号, 状态) 流。每个任务出现一次，前置已先返回或无需
复核。passed 和无需复核的行已确认，failed 未通过，skipped 因
至少一个前置未确认而跳过。无需完成 LAB-615。

confirmed 依次给出本轮补充复核通过的原始编号，允许重复投递。
原 failed 可直接收到通过回执。原 skipped 只能在全部前置确认、
已进入待送审名单后收到通过回执。未知编号、原 passed、无需复核
的编号或过早的回执均抛 ValueError。合法回执重复时不再改变状态。

按回执顺序返回元组，每项列出本次刚具备送审条件的原 skipped
编号，按 results 中的顺序组成元组，无新增记 ()。每项任务只释放
一次。进入名单仍需等待自己的通过回执，不能自动放行后继。只模拟
状态变化，不实际发送请求。不能用两个失败样本代替完整前置关系。

三条流各读一次，总输入长度 N，目标期望时间和空间 O(N+1)。
提示　类比 Java 消息消费者处理重复投递。按计划顺序建立反向索引，
思考每个任务还欠几份直接前置回执，以及何时才能安全减一。
复盘　两条路径共用一个失败点时，为什么仍要分别等待中间任务？
"""

from collections.abc import Iterable

HOOK = "resume_claim_reviews"
Ids = tuple[int, ...]
Row = tuple[int, Ids]


def solve(
    rows: Iterable[Row], results: Iterable[tuple[int, str]], confirmed: Iterable[int],
) -> tuple[Ids, ...]:
    raise NotImplementedError("TODO LAB-616")


def check():
    assert solve(iter(()), iter(()), iter(())) == ()
    rows = ((2, (2, 3)), (5, ()), (8, (1, 5)), (9, (1, 4)), (11, ()), (12, ()))
    states = ((5, "failed"), (11, "passed"), (9, "skipped"), (8, "skipped"), (2, "skipped"))

    def run(*events):
        return solve(iter(rows), iter(states), iter(events))

    assert run() == ()
    assert run(5, 5, 8, 8, 9, 2, 2) == ((9, 8), (), (), (), (2,), (), ())
    assert run(5, 9, 8) == ((9, 8), (), (2,))
    for invalid in ((99,), (11,), (12,), (9,), (5, 8, 8, 2)):
        try:
            run(*invalid)
        except ValueError:
            continue
        raise AssertionError("不得接受计划外或提前到达的回执")
    many = ((2, (1, 2, 3)), (5, ()), (7, ()), (11, ()))
    blocked = ((5, "failed"), (7, "failed"), (11, "failed"), (2, "skipped"))
    assert solve(iter(many), iter(blocked), iter((7, 5, 5, 11))) == ((), (), (), (2,))
