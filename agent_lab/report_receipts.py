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


@dataclass(frozen=True)
class ReceiptPage:
    snapshot: str
    offset: int
    items: tuple[DeliveryReceipt, ...]


@dataclass(frozen=True)
class PageLease:
    snapshot: str
    start: int
    stop: int
    expires: int


@dataclass(frozen=True)
class PageRequest:
    request_id: str
    lease: PageLease


@dataclass(frozen=True)
class PageState:
    snapshot: str
    issued: tuple[PageRequest, ...]
    active: tuple[str, ...]
    pages: tuple[ReceiptPage, ...]


@dataclass(frozen=True)
class ScanDecision:
    action: str
    wake_at: int | None = None
    ranges: tuple[tuple[int, int], ...] = ()


@dataclass(frozen=True)
class ScanBatch:
    action: str
    state: PageState
    requests: tuple[PageRequest, ...] = ()
    wake_at: int | None = None


def cap_scene(policy, case):
    if case == "trace-ackcap-demo":
        return ("任务最多查 3 次。旧快照已查 1 次，新快照连续收到两张空页。",
                "现在没有在途请求，缺口仍是 [0, 2)。第 4 次查询能发出去吗？")
    if policy.reserve_receipt_batch is None:
        raise ValueError("需要 LAB-366")
    flow = case == "trace-ackcap-flow"
    if flow and any(p is None for p in (policy.schedule_receipt_scan, policy.plan_receipt_gaps,
                                        policy.accept_receipt_page)):
        raise ValueError("需要 LAB-363 至 365")
    prior = PageRequest("R0", PageLease("old", 0, 2, 4))
    state = PageState("s", (prior,), (), ())
    lines = []
    for now, name in enumerate(("R1", "R2", "R3"), start=5):
        expected = ScanDecision("fetch", ranges=((0, 2),))
        decision = (policy.schedule_receipt_scan(state, 2, now, 2, 1, policy.plan_receipt_gaps)
                    if flow else expected)
        if decision != expected:
            raise ValueError("空页没有补入任何位置")
        batch = policy.reserve_receipt_batch(state, decision, now, 5, 3, (name,))
        if name == "R3":
            if batch != ScanBatch("exhausted", state):
                raise ValueError("累计已查三次，不能再发请求")
            lines.append("已用 3/3，仍缺 [0, 2)，停止自动补查。")
            break
        request = PageRequest(name, PageLease("s", 0, 2, now + 5))
        pending = replace(state, issued=(*state.issued, request), active=(name,))
        if batch != ScanBatch("fetch", pending, (request,)):
            raise ValueError("查询前必须登记请求和租约")
        closed = replace(pending, active=())
        state = (policy.accept_receipt_page(batch.state, name, ReceiptPage("s", 0, ()))
                 if flow else closed)
        if state != closed:
            raise ValueError("空页结束在途请求，保留查询历史")
        lines.append(f"{name} 返回空页，已用 {len(state.issued)}/3。")
    return tuple(lines)


def timer_scene(policy, case):
    if case == "trace-acktimer-demo":
        return ("第 8 秒，位置 0 已收到。A 覆盖 [1, 3)，第 10 秒到期。"
                "B 覆盖 [1, 4)，第 15 秒到期。",
                "如果没有任何新响应，首次能补查是在第几秒？如果 B 在第 9 秒只返回位置 1 呢？")
    if policy.schedule_receipt_scan is None:
        raise ValueError("需要 LAB-365")
    key = DeliveryAttempt("甲", "诊断组", "try-9", 7, "draft-3")
    item = DeliveryReceipt(key, "pending")
    a = PageRequest("A", PageLease("s", 1, 3, 10))
    b = PageRequest("B", PageLease("s", 1, 4, 15))
    head = ReceiptPage("s", 0, (item,))
    state = PageState("s", (a, b), ("A", "B"), (head,))

    def sample(snapshot, total, pages, leases, now, width, budget):
        if (snapshot, total, pages, leases, width, budget) != (
                "s", 4, (head,), (a.lease, b.lease), 2, 1):
            raise ValueError("演示探针只接受原始场景参数")
        return () if now < 15 else ((1, 3),)

    flow = case == "trace-acktimer-flow"
    if flow and (policy.plan_receipt_gaps is None or policy.accept_receipt_page is None):
        raise ValueError("需要 LAB-363、364")
    plan = policy.plan_receipt_gaps if flow else sample
    if policy.schedule_receipt_scan(state, 4, 8, 2, 1, plan) != ScanDecision("wait", 15):
        raise ValueError("第 10 秒仍有 B 覆盖，不能提前唤醒")
    if not flow:
        return ("第 15 秒首次出现可查缺口，跳过第 10 秒的空唤醒。",)
    short = ReceiptPage("s", 1, (item,))
    updated = policy.accept_receipt_page(state, "B", short)
    if updated != replace(state, active=("A",), pages=(head, short)):
        raise ValueError("B 的短页只结束 B")
    if policy.schedule_receipt_scan(updated, 4, 9, 2, 1, plan) != ScanDecision("fetch", ranges=((3, 4),)):
        raise ValueError("短页使原定时失效，第 9 秒应立即补查位置 3")
    return ("原计划第 15 秒唤醒。第 9 秒 B 返回短页，改为立即查询 [3, 4)。",)


def lease_scene(policy, case):
    if case == "trace-acklease-demo":
        return ("旧请求 R1 到期，R2 接手相同的 [2, 6)。R1 迟到，只带回位置 2 和 3。",
                "能保留这两条证据吗？此时是否应该再发一个请求去查位置 4 和 5？")
    if policy.accept_receipt_page is None:
        raise ValueError("需要 LAB-364")
    key = DeliveryAttempt("甲", "诊断组", "try-9", 7, "draft-3")
    pending = DeliveryReceipt(key, "pending")
    head = ReceiptPage("s", 0, (pending, pending))
    old = PageRequest("R1", PageLease("s", 2, 6, 10))
    new = PageRequest("R2", PageLease("s", 2, 6, 20))
    initial = PageState("s", (old, new), ("R2",), (head,))
    late = ReceiptPage("s", 2, (pending, pending))
    state = policy.accept_receipt_page(initial, "R1", late)
    if state != replace(initial, pages=(head, late)):
        raise ValueError("迟到页可补证，但不能释放接手者的租约")
    if case == "trace-acklease-conflict":
        conflict = replace(late, items=(pending, DeliveryReceipt(key, "rejected")))
        try:
            policy.accept_receipt_page(state, "R2", conflict)
        except ValueError:
            return ("位置 3 的两份记录不一致，保留原证据，交由人工核对。",)
        raise ValueError("同一快照的同一位置不能静默覆盖")
    flow = case == "trace-acklease-flow"
    if flow:
        if policy.plan_receipt_gaps is None:
            raise ValueError("需要 LAB-363")

        def gaps(current):
            leases = tuple(r.lease for r in current.issued if r.request_id in current.active)
            return policy.plan_receipt_gaps(current.snapshot, 6, current.pages, leases, 12, 4, 2)

        if gaps(state) != ():
            raise ValueError("R2 仍在途，不能重复补查")
    finished = policy.accept_receipt_page(state, "R2", late)
    if finished != replace(state, active=()):
        raise ValueError("相同证据不重复追加，但应结束响应方自己的请求")
    if flow and gaps(finished) != ((4, 6),):
        raise ValueError("短页结束后仅补查未覆盖的尾段")
    return ("R1 的迟到页已保留，R2 返回相同短页后结束。仍缺位置 4 和 5。",)


def gap_scene(policy, case):
    if case == "trace-ackgap-demo":
        return ("快照共 12 个位置。已收到 0、1、6、7，在途请求覆盖 3、4、5。",
                "一次最多取 3 条，本轮最多查两次。哪些位置还需要补查？")
    if policy.plan_receipt_gaps is None:
        raise ValueError("需要 LAB-363")
    attempt = DeliveryAttempt("甲", "诊断组", "try-9", 7, "draft-3")
    pending = DeliveryReceipt(attempt, "pending")
    sent = DeliveryReceipt(attempt, "sent", "m-42")
    source = (pending,) * 11 + (sent,)
    pages = (ReceiptPage("v", 6, source[6:8]), ReceiptPage("v", 0, source[:2]))
    leases = (PageLease("v", 3, 6, 10), PageLease("old", 8, 12, 99))

    def plan(received, now, budget, expected):
        result = policy.plan_receipt_gaps("v", 12, received, leases, now, 3, budget)
        if result != expected:
            raise ValueError("检查在途区间、租约到期边界和查询次数")
        return result

    first = plan(pages, 9, 2, ((2, 3), (8, 11)))
    if case == "trace-ackgap-budget":
        return ("先补位置 2，再补 8 到 10。本轮次数用尽，位置 11 留给下一轮。",)
    received = pages + tuple(ReceiptPage("v", start, source[start:stop]) for start, stop in first)
    plan(received, 9, 2, ((11, 12),))
    second = plan(received, 10, 2, ((3, 6), (11, 12)))
    if case == "trace-ackgap-expire":
        return ("第 10 秒租约到期，位置 3 到 5 恢复可查，位置 11 也要补齐。",)
    if policy.assemble_receipts is None or policy.resolve_delivery is None:
        raise ValueError("需要 LAB-361、362")
    tail, middle = (ReceiptPage("v", start, source[start:stop]) for start, stop in reversed(second))
    partial = received + (tail,)
    if policy.assemble_receipts(attempt, "v", 12, partial, policy.resolve_delivery) != DeliveryResolution("wait"):
        raise ValueError("已看到送达，但中间仍缺页")
    complete = partial + (middle,)
    plan(complete, 10, 2, ())
    if policy.assemble_receipts(attempt, "v", 12, complete, policy.resolve_delivery) != DeliveryResolution("sent", "m-42"):
        raise ValueError("补齐后应由完整快照确认消息编号")
    return ("末页先到，仍需等待中间页。补齐后确认送达 m-42，无需继续查询。",)


def page_scene(policy, case):
    if case == "trace-ackpage-demo":
        return ("快照有 4 条回执。两页分别覆盖位置 0、1 和 1、2。位置 0 显示已送达。",
                "收到的条数加起来是 4，能直接确认吗？若位置 3 显示拒绝呢？")
    if policy.assemble_receipts is None:
        raise ValueError("需要 LAB-362")
    flow = case == "trace-ackpage-flow"
    if flow and policy.resolve_delivery is None:
        raise ValueError("需要 LAB-361")
    attempt = DeliveryAttempt("甲", "诊断组", "try-9", 7, "draft-3")
    sent = DeliveryReceipt(attempt, "sent", "m-42")
    pending = DeliveryReceipt(attempt, "pending")
    rejected = DeliveryReceipt(attempt, "rejected")
    head = ReceiptPage("s1", 0, (sent, pending))
    middle = ReceiptPage("s1", 1, (pending, sent))
    tail = ReceiptPage("s1", 3, (rejected,))
    calls = []

    def resolve(key, items):
        calls.append((key, items))
        if flow:
            return policy.resolve_delivery(key, items)
        return DeliveryResolution("sent", "m-42")

    def check(pages, expected, complete=None):
        calls.clear()
        result = policy.assemble_receipts(attempt, "s1", 4, pages, resolve)
        wanted = [] if complete is None else [(attempt, complete)]
        if result != expected or calls != wanted:
            raise ValueError("检查覆盖位置、重叠一致性和裁决时机")

    if case == "trace-ackpage-gap":
        check((middle, head, head, replace(tail, snapshot="s0")), DeliveryResolution("wait"))
        return ("位置 3 仍缺失。旧快照不能补洞，尚未调用裁决器。",)
    if case == "trace-ackpage-overlap":
        check((head, middle, replace(tail, items=(sent,)), ReceiptPage("s1", 1, (sent,))),
              DeliveryResolution("review"))
        check((middle, head, replace(tail, items=(sent,)), head),
              DeliveryResolution("sent", "m-42"), (sent, pending, sent, sent))
        return ("同位置内容冲突时转人工。不同位置的相同回执仍按原序保留。",)
    check((head, middle), DeliveryResolution("wait"))
    check((tail, middle, head), DeliveryResolution("review"), (sent, pending, sent, rejected))
    return ("补齐前暂缓裁决。最后一页出现拒绝回执，与送达记录冲突，转人工核对。",)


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
