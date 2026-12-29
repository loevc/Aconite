"""连接池诊断综合工单。仅模拟交付前的权限快照和证据核对。"""

from .pool_trace import (Checkout, ExternalCall, HolderTime, PoolIncident, QueryCall,
                         SyncWait, WaitCitation, WaitCoverage, WaitEvidence, WaitInvestigation)


def investigate(policy):
    a = Checkout("A", 0, 0, 6)
    b = Checkout("B", 0, 0, 6, (QueryCall("q", 4, 6),))
    rows = (a, b, Checkout("C", 0, None, 6))
    timings = tuple(policy.measure_checkout(row) for row in rows)
    slices = policy.pool_timeline(rows, 2, 0, 6)
    events = policy.pool_incidents(slices, 2, 4, 0)
    if events != (PoolIncident(0, 6, 4, 6, 1, 6),) or sum(t.wait_ms for t in timings) != events[0].waiter_ms:
        raise ValueError("等待总量与拥堵事件不一致")
    holders = policy.rank_pool_holders(rows, slices, 2, events[0])
    if holders != (HolderTime("A", 6, 0, 6), HolderTime("B", 6, 2, 4)):
        raise ValueError("核对 B 的两毫秒查询")
    calls = (ExternalCall("A", "x", 0, 5), ExternalCall("B", "y", 0, 2))
    waits = (SyncWait("A", "x", 0, 5), SyncWait("B", "y", 0, 2))
    log = []

    def fetch(key):
        log.append(key)
        trace = {"A": a, "B": b}[key]
        parts = policy.trace_holder_activity(trace, slices, 2, events[0], calls)
        return policy.verify_holder_waits(key, parts, waits)

    result = policy.investigate_waits(holders, (), 5000, {"A": 3, "B": 1}, 4,
                                      policy.bound_wait_coverage, fetch)
    if log != ["B", "A"]:
        raise ValueError("先查 B，证据不足再查 A")
    return holders, result


def report_scene(policy, case):
    if case == "pool-report-demo":
        return ("非查询持有时间合计 10 连接·毫秒。A 可确认 5，B 可确认 2。",
                "报告准备引用 A 证明至少一半有同步等待证据，交付前 A 的引用权限被撤回。",
                "完整排名仍可用于内部复核。只凭 B 还能交付原结论吗？")
    release = policy.release_pool_report
    if release is None:
        raise ValueError("需要 LAB-390")
    holders = (HolderTime("A", 6, 0, 6), HolderTime("B", 6, 2, 4))
    reports = (("B", WaitEvidence(2, 0, 2, 0)), ("A", WaitEvidence(5, 0, 1, 0)))
    result = WaitInvestigation(WaitCoverage("met", 10, 7, 7), 4, ("B", "A"), (), reports)
    proof = WaitCitation("met", ("A",), 5, 9)
    flow = case == "pool-report-flow"
    if flow:
        holders, actual = investigate(policy)
        if actual != result:
            raise ValueError("先核对两份等待记录和四点开销")
        result = actual

    def fixture(rows, visible, target):
        if rows != holders or target != 5000:
            raise ValueError("交付时不能改变原排名或阈值")
        if visible == reports:
            return proof
        if visible == reports[:1]:
            return WaitCitation("unknown", (), 0, 10)
        raise ValueError("只允许传入当前可引用的记录")

    cite = policy.cite_wait_verdict if flow else fixture
    if release(holders, result, 5000, frozenset({"A", "B"}), cite) != proof:
        raise ValueError("引用 A 时应只保留其能证明的范围")
    if release(holders, result, 5000, frozenset({"B"}), cite) is not None:
        raise ValueError("仅凭 B 不能交付原结论")
    return ("两份回执都可用时，引用 A 即可证明达到一半。",
            "撤回 A 后暂停交付，保留内部调查记录。")
