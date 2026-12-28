"""LAB-275 多次改口后，Agent 应该采用哪条回复？

发送前，消息源为同一问题同一报告版本封存了一批回复，count 是已知总条数。
序号按用户提交顺序从 1 到 count 连续分配。传输可能乱序、重复、缺失，或夹带
其他问题和版本的事件。只处理 question、revision 同时匹配的记录。

完全相同的重复记录只算一次。同号内容不同、序号越界或序号不是整数（含 bool）
抛 ValueError，优先于缺失检查。count 是正整数，选项已校验。缺任一序号返回 None。
齐全时返回按序首次 cancel 的原事件，取消后必须另开问题。没有取消时返回最后一条，
即使它是 unclear 也不能退回先前授权。不得修改输入。

提示：类比 Go 消费者按分区和偏移量整理消息。区分消息到达顺序和业务发生顺序。
复盘：如果消息源没有封存批次，仅凭目前看到的最大序号能证明授权仍然有效吗？
"""

from .localized_report import Reply, ReplyEvent

HOOK = "reconcile_replies"


def solve(question: str, revision: int, count: int, events: tuple[ReplyEvent, ...]) -> ReplyEvent | None:
    raise NotImplementedError("TODO LAB-275")


def check():
    def event(seq, choice):
        return ReplyEvent(seq, Reply("x", 8, choice))

    first = event(1, "summary")
    changed = event(2, "full")
    cancel = event(2, "cancel")
    last = event(3, "unclear")
    noise = (ReplyEvent(2, Reply("y", 8, "cancel")), ReplyEvent(2, Reply("x", 7, "cancel")))
    assert solve("x", 8, 2, (changed, first, *noise, first)) == changed
    assert solve("x", 8, 3, (last, changed, first)) == last
    assert solve("x", 8, 3, (last, first, cancel, cancel)) == cancel
    assert solve("x", 8, 3, (event(3, "cancel"), cancel, first)) == cancel
    assert solve("x", 8, 3, (first, *noise, last)) is None
    assert solve("x", 8, 3, (first, cancel)) is None
    assert solve("x", 8, 1, ()) is None
    for batch in ((changed, cancel), (event(0, "full"),), (event(4, "full"),), (event(True, "full"),)):
        try:
            solve("x", 8, 3, batch)
        except ValueError:
            continue
        raise AssertionError("缺号不能掩盖序号错误或冲突")
