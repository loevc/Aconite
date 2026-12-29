"""共享报告网关的离线回执。核验过程只使用投递标识，不保存报告正文。"""

from dataclasses import dataclass, replace

from .usage_report import ReportItem, ReportSnapshot, UsageReport


@dataclass(frozen=True)
class DeliveryAttempt:
    owner: str
    room: str
    attempt_id: str
    revision: int
    draft_id: str


@dataclass(frozen=True)
class DeliveryReceipt:
    attempt: DeliveryAttempt
    state: str
    message_id: str | None = None


@dataclass(frozen=True)
class DeliveryResolution:
    action: str
    message_id: str | None = None


def receipt_scene(policy, case):
    if case == "trace-ackcheck-demo":
        return ("网关接收第 7 版报告后连接超时。只读副本暂时查不到消息。",
                "这能证明未发送吗？如果稍后出现同一尝试的送达回执，应该怎么做？")
    if policy.resolve_delivery is None:
        raise ValueError("需要 LAB-361")
    attempt = DeliveryAttempt("甲", "诊断组", "try-9", 7, "draft-3")
    pending = DeliveryReceipt(attempt, "pending")
    sent = DeliveryReceipt(attempt, "sent", "m-42")
    rejected = DeliveryReceipt(attempt, "rejected")
    unrelated = replace(sent, attempt=replace(attempt, room="另一组"))

    def check(receipts, expected):
        if policy.resolve_delivery(attempt, receipts) != expected:
            raise ValueError("核对投递身份、终态证据及是否允许重新生成")

    if case == "trace-ackcheck-gap":
        check((), DeliveryResolution("wait"))
        check((pending, unrelated), DeliveryResolution("wait"))
        check((rejected, pending, rejected), DeliveryResolution("regenerate"))
        return ("查无记录时保持等待。网关明确拒绝后才能重新加载权限并生成。",)
    if case == "trace-ackcheck-conflict":
        check((sent, rejected), DeliveryResolution("review"))
        check((sent, replace(sent, message_id="m-43")), DeliveryResolution("review"))
        return ("终态冲突，停止自动交付，交由人工核对。",)
    if policy.deliver_report is None:
        raise ValueError("需要 LAB-360")
    snapshot = ReportSnapshot(7, UsageReport((ReportItem("held", None, 5),), False))
    journal = []
    failure = TimeoutError("网关回执丢失")

    def gateway(version, body):
        if version != attempt.revision or body != "模拟摘要":
            raise ValueError("投递版本或草稿有误")
        journal.append(sent)
        raise failure

    try:
        policy.deliver_report(lambda: snapshot, lambda _: "模拟摘要", gateway, 3)
    except TimeoutError as exc:
        if exc is not failure:
            raise
    else:
        raise ValueError("LAB-360 应传播网关超时")
    if journal != [sent]:
        raise ValueError("超时后不能直接重发")
    check((pending, unrelated), DeliveryResolution("wait"))
    check((*journal, pending, *journal), DeliveryResolution("sent", "m-42"))
    return ("网关只接收一次。副本追上后确认消息 m-42 已送达，无需重新生成。",)
