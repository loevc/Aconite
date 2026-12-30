"""LAB-476 并行复核选出了方案，撤销其余任务后能立即释放预算吗？

caps 只列已请求撤销的任务编号和各自预留的费用上限，都是非负整数。
此时 LAB-475 已经选定方案。迟到的完成结果只能用于结算，不能改选。
receipts 是单次迭代器，每项为 (任务编号, 状态, 累计费用)。
running 表示仍在执行，done 和 cancelled 都是终态，费用均可能非零。

最多读取 limit 条回执，limit 非负。所有任务都有终态时立即停止，
不能吃掉队列里的下一条消息。未知编号和重复回执也占读取名额。
忽略未知编号。运行中回执可能乱序，取已知最高费用。终态金额为
最终费用。若任何金额超出 [0, 上限]、运行费用超过最终费用，或同一
任务收到不同的终态记录（状态或金额不同），立即抛出 ValueError。
只检查实际读到的回执，终态后的迟到进度仍须核对。

返回 (已知最低总费用, 仍需预留的额外金额, 待确认编号升序元组)。
未收到回执的任务已知费用为 0。已终结的任务不再预留，未终结的
任务必须保证已知费用加额外预留足以覆盖上限。不得修改 caps。

提示　类比 Go context 取消后等待工作协程退出。分别记录是否退出
和已经消耗的金额。累计回执不能逐条相加。无需完成 LAB-475。
复盘　若下一轮复用了相同任务编号，如何区分迟到回执和新任务？
"""

from collections.abc import Iterator

HOOK = "drain_review_cancellations"
Receipt = tuple[int, str, int]


def solve(caps: dict[int, int], receipts: Iterator[Receipt],
          limit: int) -> tuple[int, int, tuple[int, ...]]:
    raise NotImplementedError("TODO LAB-476")


def check():
    caps = {9: 7, 2: 5, 4: 0}
    stream = iter(((99, "done", 8), (9, "running", 3), (9, "running", 1),
                   (2, "cancelled", 2), (2, "cancelled", 2), (2, "running", 1),
                   (9, "done", 6), (4, "cancelled", 0), (8, "done", 1)))
    assert solve({}, stream, 3) == (0, 0, ())
    assert solve(caps, stream, 0) == (0, 12, (2, 4, 9))
    assert solve(caps, stream, 6) == (5, 4, (4, 9))
    assert next(stream) == (9, "done", 6)
    assert solve({4: 0}, stream, 5) == (0, 0, ())
    assert next(stream) == (8, "done", 1)
    assert caps == {9: 7, 2: 5, 4: 0}
    assert solve(caps, iter(((9, "done", 6),)), 5) == (6, 5, (2, 4))
    for bad in (
        ((9, "running", -1),), ((2, "done", 6),),
        ((9, "running", 4), (9, "cancelled", 3)),
        ((9, "done", 3), (9, "running", 4)),
        ((9, "done", 3), (9, "cancelled", 3)),
        ((9, "cancelled", 3), (9, "cancelled", 4)),
    ):
        try:
            solve(caps, iter(bad), 2)
        except ValueError:
            continue
        raise AssertionError("应拒绝越界费用或矛盾回执")
