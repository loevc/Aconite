"""LAB-361 共享报告发送超时，怎样从乱序回执判断能否再次生成？

attempt 是网关调用前保存的可信投递标识，receipts 是多个副本返回的回执。
同一尝试可能重复出现，顺序不代表新旧。先按 owner、room、attempt_id
匹配，忽略其他尝试，包括其格式错误。同一尝试只能绑定一版授权和一份草稿。
若匹配记录中的 revision 或 draft_id 与原值不一致，必须转人工核对。

合法状态为 pending、rejected、sent。前两者的 message_id 必须为 None。
sent 要求 message_id 是非空字符串，按原值比较。未知状态或非法字段转人工。
rejected 是网关确认该尝试未发送且不会再执行的终态。查无记录不代表拒绝。

返回 DeliveryResolution(action, message_id)。按下列优先级裁决：
1. 标识冲突、非法记录、多个不同的送达编号或同时出现送达和拒绝，返回 review。
2. 有一致的送达凭据，返回 sent 并保留唯一编号。
3. 有明确拒绝，返回 regenerate，后续必须重新核对权限并生成新草稿。
4. 其余情况返回 wait。除 sent 外均不带消息编号。

这里只裁决，不发送。提示：类比 Go 消费者合并多个副本的响应，考虑第一条
终态之后还能否提前返回。复盘：为什么给旧草稿换一个尝试编号直接重发仍有风险？
"""

from dataclasses import replace
from itertools import permutations

from .report_receipts import DeliveryAttempt, DeliveryReceipt, DeliveryResolution

HOOK = "resolve_delivery"


def solve(attempt: DeliveryAttempt, receipts: tuple[DeliveryReceipt, ...]) -> DeliveryResolution:
    raise NotImplementedError("TODO LAB-361")


def check():
    key = DeliveryAttempt("甲", "群组", "a", 7, "d")
    sent = DeliveryReceipt(key, "sent", "m")
    wait = DeliveryReceipt(key, "pending")
    denied = DeliveryReceipt(key, "rejected")
    review = DeliveryResolution("review")
    assert solve(key, ()) == DeliveryResolution("wait")
    assert solve(key, (wait, wait)) == DeliveryResolution("wait")
    for field in ("owner", "room", "attempt_id"):
        foreign = replace(sent, attempt=replace(key, **{field: "other"}))
        assert solve(key, (foreign, replace(foreign, state="invalid"))) == DeliveryResolution("wait")
        assert solve(key, (foreign, denied)) == DeliveryResolution("regenerate")
    for records, expected in (
        ((wait, sent, sent), DeliveryResolution("sent", "m")),
        ((denied, denied, wait), DeliveryResolution("regenerate")),
        ((denied, wait, sent), review),
        ((sent, wait, replace(sent, message_id="M")), review),
    ):
        for ordering in permutations(records):
            assert solve(key, ordering) == expected
    for malformed in (replace(sent, attempt=replace(key, revision=8)),
                      replace(wait, attempt=replace(key, draft_id="d2")),
                      replace(sent, state="unknown"), replace(wait, message_id="m"),
                      replace(denied, message_id="m"), replace(sent, message_id=""),
                      replace(sent, message_id=2), replace(sent, message_id=None)):
        assert solve(key, (sent, malformed)) == review
        assert solve(key, (malformed,)) == review
