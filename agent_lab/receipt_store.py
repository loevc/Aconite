"""单个投递任务的进程内版本存储，用可重复的交错顺序演练争用。"""

from dataclasses import replace
from threading import Lock

from .report_receipts import (DeliveryAttempt, DeliveryReceipt, PageLease, PageRequest,
                              PageState, ReceiptPage, ScanBatch, ScanDecision)


class ReceiptStore:
    def __init__(self, state: PageState):
        self._lock = Lock()
        self._state = state
        self._version = 0

    def read(self) -> tuple[int, PageState]:
        with self._lock:
            return self._version, self._state

    def commit(self, version: int, state: PageState) -> bool:
        with self._lock:
            if version != self._version:
                return False
            self._state = state
            self._version += 1
            return True


class LostReplyStore(ReceiptStore):
    """模拟写入已完成、成功响应在返回前丢失。"""

    def commit(self, version: int, state: PageState) -> bool:
        if super().commit(version, state):
            raise TimeoutError("登记响应丢失")
        return False


def dispatch_scene(policy, case):
    if case == "trace-ackdispatch-demo":
        return ("A、B、C 依次负责 [0, 2)、[2, 4)、[4, 6)。C 已尝试发送，结果未知。",
                "旧请求迟到，补齐位置 0、1、2。A、B、C 均在租期内，哪些还能交给发送器？")
    select = policy.select_receipt_dispatch
    if select is None:
        raise ValueError("需要 LAB-369")
    flow = case == "trace-ackdispatch-flow"
    if flow and (policy.accept_receipt_page is None or policy.reconcile_receipt_commit is None):
        raise ValueError("需要 LAB-364 和 368")
    old = PageRequest("old", PageLease("s", 0, 6, 5))
    base = (3, PageState("s", (old,), (), ()))
    batch = tuple(PageRequest(name, PageLease("s", i, i + 2, 15))
                  for name, i in zip("ABC", (0, 2, 4)))
    saved = PageState("s", (old, *batch), ("A", "B", "C"), ())
    item = DeliveryReceipt(DeliveryAttempt("甲", "诊断组", "t", 1, "d"), "pending")
    page = ReceiptPage("s", 0, (item,) * 3)
    expected = replace(saved, pages=(page,))
    current = policy.accept_receipt_page(saved, "old", page) if flow else expected
    if current != expected:
        raise ValueError("旧页应保留三个位置及全部新租约")
    observed = (5, current)
    status = policy.reconcile_receipt_commit(base, batch, observed) if flow else "committed"
    if status != "committed":
        raise ValueError("迟到页不改变登记历史")
    attempted = frozenset({"C"})
    if select(status, batch, current, 9, attempted) != (batch[1],):
        raise ValueError("仅 B 仍缺位置且没有尝试发送，须保留原区间")
    if select(status, batch, current, 15, attempted) != ():
        raise ValueError("租约到期后不得继续交出旧请求")
    return ("第 9 秒只交出完整的 B。第 15 秒若还没发，须重新规划。",)


def write_scene(policy, case):
    if case == "trace-ackwrite-demo":
        return ("版本 0 的登记请求超时。第一次回读仍是版本 0。稍后版本变为 1。",
                "如果新增的是另一批请求，原写入还能成功吗？如果新增的是自己的批次呢？")
    reconcile = policy.reconcile_receipt_commit
    if reconcile is None:
        raise ValueError("需要 LAB-368")
    initial = PageState("s", (), (), ())
    a = PageRequest("A", PageLease("s", 0, 2, 12))
    saved = replace(initial, issued=(a,), active=("A",))
    if case == "trace-ackwrite-fence":
        store = ReceiptStore(initial)
        base = store.read()
        if reconcile(base, (a,), store.read()) != "pending":
            raise ValueError("相同版本仍可能接纳迟到写入")
        b = replace(a, request_id="B")
        store.commit(0, replace(initial, issued=(b,), active=("B",)))
        if reconcile(base, (a,), store.read()) != "superseded" or store.commit(0, saved):
            raise ValueError("版本已推进，旧写入无法再登记")
        return ("第一次回读仍待确认。B 登记后，原版本的 A 已无法写入。",)
    if policy.claim_receipt_batch is None:
        raise ValueError("需要 LAB-367")
    store = LostReplyStore(initial)
    base = store.read()
    prepared = []

    def prepare(state):
        prepared.append(state)
        return ScanBatch("fetch", saved, (a,))

    try:
        policy.claim_receipt_batch(store, prepare, 2)
    except TimeoutError:
        if prepared != [initial] or store.read() != (1, saved):
            raise ValueError("确认写入超时后没有重复登记")
    else:
        raise ValueError("登记超时应交由上层核对")
    if reconcile(base, (a,), store.read()) != "committed":
        raise ValueError("登记已生效，不能重复计费")
    return ("版本 1 已记录 A。只确认登记成功，网关是否收到仍未知。",)


def race_scene(policy, case):
    if case == "trace-ackrace-demo":
        return ("只剩一个查询名额。甲乙同时读取版本 0，分别拟定请求 A 和 B。乙先登记成功。",
                "甲的候选批次里仍有 A。谁能把请求交给网关？甲重读时应该看到什么？")
    if policy.claim_receipt_batch is None:
        raise ValueError("需要 LAB-367")
    flow = case == "trace-ackrace-flow"
    if flow and policy.reserve_receipt_batch is None:
        raise ValueError("需要 LAB-366")
    initial = PageState("s", (), (), ())
    store = ReceiptStore(initial)
    decision = ScanDecision("fetch", ranges=((0, 1),))
    winner = PageRequest("B", PageLease("s", 1, 2, 12))
    a = PageRequest("A", PageLease("s", 0, 1, 12))
    saved = replace(initial, issued=(winner,), active=("B",))
    observed = []

    def prepare(state):
        observed.append(state)
        if flow:
            candidate = policy.reserve_receipt_batch(state, decision, 7, 5, 1, ("A",))
        elif state == initial:
            candidate = ScanBatch("fetch", replace(initial, issued=(a,), active=("A",)), (a,))
        else:
            candidate = ScanBatch("exhausted", state)
        if len(observed) == 1:
            if candidate.action != "fetch" or candidate.requests != (a,):
                raise ValueError("甲应先拟定 A")
            if not store.commit(0, saved):
                raise ValueError("乙应先占用最后的名额")
        return candidate

    result = policy.claim_receipt_batch(store, prepare, 2)
    if observed != [initial, saved] or result != ScanBatch("exhausted", saved):
        raise ValueError("甲必须丢弃 A，重读后检查剩余额度")
    if store.read() != (1, saved):
        raise ValueError("只读结果不得推进版本")
    return ("乙登记 B，版本变为 1。甲重读后额度耗尽，未交出 A。",)
