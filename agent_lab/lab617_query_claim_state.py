"""LAB-617 回看旧报告时，怎样避免把后来的补审结果写回过去？

results 按计划给出 (原始编号, 初始状态)，编号唯一，状态为
"passed"、"failed" 或 "skipped"。只查询本轮计划内的任务。
confirmed 是补审通过的编号流，released 与它逐项对应，列出
每次通过后刚可送审的编号元组。两条流长度必须一致，任一侧
多出记录都抛 ValueError，即使没有查询。对应部分符合下述规则。

时点 0 表示补审前。时点 t 表示前 t 条通过回执和对应的送审名单
已一起生效。failed 可直接补审通过。skipped 首次出现在名单中
变为 "ready"，只有之后收到自己的通过回执才变为 "passed"。
通过状态保持不变。重复回执仍占一个时点，对应空名单。无需完成
LAB-616，不执行送审，也不改动历史报告。

queries 按任意顺序给出 (时点, 原始编号)，可重复。按查询顺序
返回状态字符串元组。负时点、超过回执总数或未知编号抛 ValueError。
四条输入流均只能遍历一次。总输入长度 N，计划内任务数 V。
目标期望时间 O(N+1)，除返回结果外空间 O(V+1)，不要存每轮快照。
提示　类比 Java 服务的历史状态查询。每个任务最多发生几次状态
变化？哪些首次出现的位置足以回答乱序查询？
复盘　若同一回执重复投递，为什么不能用最后一次出现的位置？
"""

from collections.abc import Iterable

HOOK = "query_claim_state"


def solve(
    results: Iterable[tuple[int, str]], confirmed: Iterable[int],
    released: Iterable[tuple[int, ...]], queries: Iterable[tuple[int, int]],
) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-617")


def check():
    assert solve(iter(()), iter(()), iter(()), iter(())) == ()
    states = ((5, "failed"), (7, "passed"), (9, "skipped"), (2, "skipped"))
    events = (5, 5, 9, 9)
    batches = ((9,), (), (2,), ())

    def run(queries, confirmations=events, releases=batches):
        return solve(iter(states), iter(confirmations), iter(releases), iter(queries))

    assert run(((0, 7), (0, 5), (0, 2)), (), ()) == ("passed", "failed", "skipped")
    assert run(((4, 2), (1, 5), (3, 9), (2, 9), (0, 9), (1, 9), (2, 2), (4, 2))) == (
        "ready", "passed", "passed", "ready", "skipped", "ready", "skipped", "ready")
    for queries, left, right in (
        ((), events[:-1], batches), ((), events, batches[:-1]),
        (((-1, 5),), events, batches), (((5, 7),), events, batches),
        (((0, 7), (4, 88)), events, batches),
    ):
        try:
            run(queries, left, right)
        except ValueError:
            continue
        raise AssertionError("必须拒绝错位的记录或越界查询")
