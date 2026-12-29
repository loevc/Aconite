"""单发送者演练。分页查询只读，回执由内存网关按脚本提供。"""

from dataclasses import dataclass, replace

from .receipt_store import ReceiptStore
from .report_receipts import (DeliveryAttempt, DeliveryReceipt, DeliveryResolution,
                              PageLease, PageRequest, PageState, ReceiptPage, ScanBatch)


@dataclass(frozen=True)
class DispatchCheckpoint:
    state: PageState
    attempted: frozenset[str]


def receipt_run_scene(policy, case):
    if case == "trace-ackrun-demo":
        return ("先查 A，再查 B。A 已返回 pending，B 超时。重启后 B 的 sent 回执才到。",
                "在哪些时刻保存进度，才能既保留 A，又不重复查 B？")
    if policy.run_receipt_batch is None:
        raise ValueError("需要 LAB-370")
    flow = case == "trace-ackrun-flow"
    key = DeliveryAttempt("甲", "诊断组", "t", 1, "d")
    head = ReceiptPage("s", 0, (DeliveryReceipt(key, "pending"),))
    tail = ReceiptPage("s", 1, (DeliveryReceipt(key, "sent", "m7"),))
    initial = PageState("s", (), (), ())
    a = PageRequest("A", PageLease("s", 0, 1, 12))
    b = PageRequest("B", PageLease("s", 1, 2, 12))
    batch = (a, b)
    saved = PageState("s", batch, ("A", "B"), ())
    partial = replace(saved, active=("B",), pages=(head,))
    store = ReceiptStore(initial)
    base = store.read()
    selected = batch
    if flow:
        def prepare(state):
            decision = policy.schedule_receipt_scan(state, 2, 7, 1, 2, policy.plan_receipt_gaps)
            return policy.reserve_receipt_batch(state, decision, 7, 5, 2, ("A", "B"))

        if policy.claim_receipt_batch(store, prepare, 2) != ScanBatch("fetch", saved, batch):
            raise ValueError("应登记 A 和 B 两个单页请求")
        observed = store.read()
        status = policy.reconcile_receipt_commit(base, batch, observed)
        if observed != (1, saved) or status != "committed":
            raise ValueError("必须先确认登记")
        selected = policy.select_receipt_dispatch(status, batch, saved, 7, frozenset())
        if selected != batch:
            raise ValueError("首次应查询两页")
    log = []
    marks = []

    def save(checkpoint):
        marks.append(checkpoint)
        log.append("save")

    def fetch(request):
        log.append(request.request_id)
        if request == a:
            return head
        if request == b:
            raise TimeoutError("B 暂无响应")
        raise ValueError("未知请求")

    def accept(state, name, page):
        if (state, name, page) != (saved, "A", head):
            raise ValueError("首次只收到 A")
        return policy.accept_receipt_page(state, name, page) if flow else partial

    start = DispatchCheckpoint(saved, frozenset())
    end = DispatchCheckpoint(partial, frozenset({"A", "B"}))
    result = policy.run_receipt_batch(start, selected, save, fetch, accept)
    if log != ["save", "A", "save", "save", "B"] or marks != [
            DispatchCheckpoint(saved, frozenset({"A"})),
            DispatchCheckpoint(partial, frozenset({"A"})), end] or result != end:
        raise ValueError("发送前保存编号，接收后保存证据，超时停在最后一次保存处")
    lines = ("A 的证据已保存，B 超时。重启时两次尝试均有记录。",)
    if not flow:
        return lines
    restart = marks[-1]
    if policy.select_receipt_dispatch(status, batch, restart.state, 8, restart.attempted) != ():
        raise ValueError("不得重复发送 B")
    done = policy.accept_receipt_page(restart.state, "B", tail)
    if done != replace(partial, active=(), pages=(head, tail)):
        raise ValueError("迟到的 B 应补齐最后一页")
    verdict = policy.assemble_receipts(key, "s", 2, done.pages, policy.resolve_delivery)
    if verdict != DeliveryResolution("sent", "m7"):
        raise ValueError("核对完整回执后应确认消息 m7")
    return (*lines, "B 迟到，核对两页后确认报告已送达，消息编号 m7。")
