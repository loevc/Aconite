"""单个投递任务的进程内版本存储，用可重复的交错顺序演练争用。"""

from dataclasses import replace
from threading import Lock

from .report_receipts import PageLease, PageRequest, PageState, ScanBatch, ScanDecision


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
