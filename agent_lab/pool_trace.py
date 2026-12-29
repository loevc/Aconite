"""只读连接池观测样本。应用进程内的单调时钟，单位为毫秒。"""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class QueryCall:
    call_id: str
    start: int
    end: int


@dataclass(frozen=True)
class Checkout:
    request_id: str
    requested: int
    acquired: int | None
    finished: int
    calls: tuple[QueryCall, ...] = ()


@dataclass(frozen=True)
class PoolTiming:
    wait_ms: int
    held_ms: int
    query_ms: int
    outside_query_ms: int


@dataclass(frozen=True)
class PoolSlice:
    start: int
    end: int
    held: int
    waiting: int


@dataclass(frozen=True)
class PoolIncident:
    start: int
    end: int
    triggered_at: int
    busy_ms: int
    peak_waiting: int
    waiter_ms: int


@dataclass(frozen=True)
class HolderTime:
    request_id: str
    held_ms: int
    query_ms: int
    outside_query_ms: int


@dataclass(frozen=True)
class ExternalCall:
    request_id: str
    span_id: str
    start: int
    end: int


@dataclass(frozen=True)
class ActivitySlice:
    start: int
    end: int
    spans: tuple[str, ...]


@dataclass(frozen=True)
class SyncWait:
    request_id: str
    span_id: str
    start: int
    end: int


@dataclass(frozen=True)
class WaitEvidence:
    confirmed_ms: int
    overlap_only_ms: int
    uncovered_ms: int
    conflict_ms: int


@dataclass(frozen=True)
class WaitCoverage:
    verdict: str
    total_ms: int
    minimum_ms: int
    maximum_ms: int
    missing: tuple[str, ...] = ()


@dataclass(frozen=True)
class WaitInvestigation:
    coverage: WaitCoverage
    spent: int
    attempted: tuple[str, ...]
    timeouts: tuple[str, ...]
    reports: tuple[tuple[str, WaitEvidence], ...]


@dataclass(frozen=True)
class WaitCitation:
    verdict: str
    sources: tuple[str, ...]
    minimum_ms: int
    maximum_ms: int


CASES = {"pool-report-demo": (), "pool-report-revoke": (390,),
         "pool-report-flow": tuple(range(381, 391)),
         "pool-cite-demo": (), "pool-cite-below": (389,), "pool-cite-flow": (387, 389),
         "pool-probe-demo": (), "pool-probe-timeout": (388,), "pool-probe-flow": (387, 388),
         "pool-coverage-demo": (), "pool-coverage-partial": (387,), "pool-coverage-flow": (386, 387),
         "pool-wait-demo": (), "pool-wait-conflict": (386,), "pool-wait-flow": (385, 386),
         "pool-activity-demo": (), "pool-activity-overlap": (385,), "pool-activity-flow": (384, 385),
         "pool-holder-demo": (), "pool-holder-gap": (384,), "pool-holder-flow": (382, 383, 384),
         "pool-alert-demo": (), "pool-alert-gap": (383,), "pool-alert-flow": (382, 383),
         "pool-time-demo": (), "pool-time-replay": (381,), "pool-time-invalid": (381,),
         "pool-load-demo": (), "pool-load-overlap": (382,), "pool-load-flow": (381, 382)}


def read_checkout():
    first = QueryCall("q1", 810, 830)
    second = QueryCall("q2", 930, 960)
    return Checkout("req-7", 0, 800, 1000, (second, first, second))


def load_scene(policy, case):
    traces = (Checkout("A", 0, 0, 8), Checkout("B", 0, 0, 10), Checkout("C", 4, 8, 12),
              Checkout("D", 6, None, 9), Checkout("E", 11, None, 13))
    if case == "pool-load-demo":
        lines = ["容量 2，观察窗口 [0, 14) ms。"]
        for row in traces:
            event = f"{row.acquired} 取得，{row.finished} 归还" if row.acquired is not None else f"{row.finished} 超时"
            lines.append(f"{row.request_id} 在 {row.requested} 申请，{event}。")
        return (*lines, "哪些时段满池且有人等待？各请求等待时长之和与这些时段的总长度相同吗？")
    if policy.pool_timeline is None:
        raise ValueError("需要 LAB-382")
    flow = case == "pool-load-flow"
    if flow:
        if policy.measure_checkout is None:
            raise ValueError("需要 LAB-381")
        elapsed = sum(policy.measure_checkout(row).wait_ms for row in traces)
        if elapsed != 9:
            raise ValueError("超时请求也有等待时间")
    slices = policy.pool_timeline(traces, 2, 0, 14)
    expected = (PoolSlice(0, 4, 2, 0), PoolSlice(4, 6, 2, 1), PoolSlice(6, 8, 2, 2),
                PoolSlice(8, 9, 2, 1), PoolSlice(9, 10, 2, 0), PoolSlice(10, 11, 1, 0),
                PoolSlice(11, 12, 1, 1), PoolSlice(12, 13, 0, 1), PoolSlice(13, 14, 0, 0))
    if slices != expected:
        raise ValueError("核对第 8 毫秒的同时交接，以及 E 等待时的空闲容量")
    busy = sum(s.end - s.start for s in slices if s.held == 2 and s.waiting)
    lines = (f"满池且有人等待共 {busy} ms。E 等待时持有数始终低于容量。",)
    if not flow:
        return lines
    weighted = sum((s.end - s.start) * s.waiting for s in slices)
    if weighted != elapsed:
        raise ValueError("等待人数对时间的积分应等于各请求等待时长之和")
    return (*lines, f"逐请求累计等待 {elapsed} ms，其中包含多人同时等待和未满池时的等待。")


def alert_scene(policy, case):
    if case == "pool-alert-demo":
        return ("池容量 1，连接在 [0, 12) 一直被占用。三个请求分别等待 [1, 4)、[5, 9)、[6, 8) ms。",
                "允许合并间隔不超过 1 ms 的拥堵段，累计拥堵 5 ms 才告警。",
                "最早何时告警？间隔和多人重叠分别影响哪些统计量？")
    if policy.pool_incidents is None:
        raise ValueError("需要 LAB-383")
    slices = (PoolSlice(0, 1, 1, 0), PoolSlice(1, 4, 1, 1), PoolSlice(4, 5, 1, 0),
              PoolSlice(5, 6, 1, 1), PoolSlice(6, 8, 1, 2), PoolSlice(8, 9, 1, 1),
              PoolSlice(9, 12, 1, 0))
    if case == "pool-alert-flow":
        if policy.pool_timeline is None:
            raise ValueError("需要 LAB-382")
        rows = (Checkout("A", 0, 0, 12), Checkout("B", 1, None, 4),
                Checkout("C", 5, None, 9), Checkout("D", 6, None, 8))
        actual = policy.pool_timeline(rows, 1, 0, 12)
        if actual != slices:
            raise ValueError("先检查三次超时的等待区间")
        slices = actual
    if policy.pool_incidents(slices, 1, 5, 0) != ():
        raise ValueError("间隔不合并时，两段都不足 5 ms")
    alerts = policy.pool_incidents(slices, 1, 5, 1)
    if alerts != (PoolIncident(1, 9, 7, 7, 2, 9),):
        raise ValueError("间隔只连接事件，不累计拥堵时间。多人等待也不能让告警提前")
    alert = alerts[0]
    return (f"第 {alert.triggered_at} ms 触发，事件跨度 {alert.end - alert.start} ms，"
            f"实际拥堵 {alert.busy_ms} ms。",
            f"等待峰值 {alert.peak_waiting} 人，拥堵期间累计等待 {alert.waiter_ms} 人·毫秒。")


def holder_scene(policy, case):
    if case == "pool-holder-demo":
        return ("容量 2，实际拥堵为 [1, 4) 和 [5, 9) ms，合并为一条告警。",
                "A 全程持有，查询 [2, 7)。B 持有到第 6 ms，全程查询。C 接替 B 后没有查询。",
                "哪些请求在拥堵期间持有连接却未调用查询？第 4 至 5 ms 算不算？")
    if policy.rank_pool_holders is None:
        raise ValueError("需要 LAB-384")
    q = QueryCall("q", 2, 7)
    a = Checkout("A", 0, 0, 12, (q, q))
    b = Checkout("B", 0, 0, 6, (QueryCall("q", 0, 6),))
    c = Checkout("C", 6, 6, 12)
    rows = (c, a, b, Checkout("D", 1, None, 4), Checkout("E", 5, None, 9),
            Checkout("F", 6, None, 8), a)
    slices = (PoolSlice(0, 1, 2, 0), PoolSlice(1, 4, 2, 1), PoolSlice(4, 5, 2, 0),
              PoolSlice(5, 6, 2, 1), PoolSlice(6, 8, 2, 2), PoolSlice(8, 9, 2, 1),
              PoolSlice(9, 12, 2, 0))
    event = PoolIncident(1, 9, 7, 7, 2, 9)
    if case == "pool-holder-flow":
        if policy.pool_timeline is None or policy.pool_incidents is None:
            raise ValueError("需要 LAB-382 和 383")
        actual = policy.pool_timeline(rows, 2, 0, 12)
        if actual != slices:
            raise ValueError("B 和 C 同时交接，持有数应保持为 2")
        events = policy.pool_incidents(actual, 2, 5, 1)
        if events != (event,):
            raise ValueError("告警跨度为 8 ms，实际拥堵为 7 ms")
        slices, event = actual, events[0]
    holders = policy.rank_pool_holders(rows, slices, 2, event)
    if holders != (HolderTime("A", 7, 4, 3), HolderTime("C", 3, 0, 3), HolderTime("B", 4, 4, 0)):
        raise ValueError("检查宽限间隔和请求内去重，非查询时间相同时优先列出持有更久的请求")
    total = sum(h.held_ms for h in holders)
    return (f"实际拥堵 {event.busy_ms} ms，两条连接合计占用 {total} 连接·毫秒。",
            "A 和 C 各有 3 ms 的持有时间未被查询调用覆盖。仅凭这些记录不能确认泄漏。")


def activity_scene(policy, case):
    if case == "pool-activity-demo":
        return ("A 在 [0, 12) 持有连接，拥堵区间为 [1, 10)，查询区间为 [4, 6)。",
                "A 的两个外部调用分别覆盖 [2, 8) 和 [3, 7)，B 的外部调用覆盖 [0, 12)。",
                "A 的非查询持有时间中，有多少与外部调用重叠？哪些时段仍缺少记录？")
    if policy.trace_holder_activity is None:
        raise ValueError("需要 LAB-385")
    a = Checkout("A", 0, 0, 12, (QueryCall("q", 4, 6),))
    b = Checkout("B", 1, None, 10)
    slices = (PoolSlice(0, 1, 1, 0), PoolSlice(1, 10, 1, 1), PoolSlice(10, 12, 1, 0))
    event = PoolIncident(1, 10, 6, 9, 1, 9)
    calls = (ExternalCall("A", "y", 3, 7), ExternalCall("A", "x", 2, 8),
             ExternalCall("B", "x", 0, 12))
    holder = HolderTime("A", 9, 2, 7)
    if case == "pool-activity-flow":
        if policy.rank_pool_holders is None:
            raise ValueError("需要 LAB-384")
        ranked = policy.rank_pool_holders((a, b), slices, 1, event)
        if ranked != (holder,):
            raise ValueError("只有 A 在拥堵期间持有连接")
        holder = ranked[0]
    parts = policy.trace_holder_activity(a, slices, 1, event, calls)
    expected = (ActivitySlice(1, 2, ()), ActivitySlice(2, 3, ("x",)), ActivitySlice(3, 4, ("x", "y")),
                ActivitySlice(6, 7, ("x", "y")), ActivitySlice(7, 8, ("x",)), ActivitySlice(8, 10, ()))
    if parts != expected:
        raise ValueError("仅保留 A 的非查询时段，保留无记录区间和并行调用编号")
    covered = sum(p.end - p.start for p in parts if p.spans)
    return (f"A 的 {holder.outside_query_ms} ms 非查询持有时间中，有 {covered} ms 与外部调用重叠。",
            f"其余 {holder.outside_query_ms - covered} ms 缺少记录。时间重叠不能证明调用阻塞了归还。")


def wait_scene(policy, case):
    if case == "pool-wait-demo":
        return ("A 在 [0, 10) 持有连接且一直有人排队。外部调用 x 活跃于 [1, 8)，y 活跃于 [3, 6)。",
                "持有连接的线程只在 [2, 5) 留下等待 x 的记录。",
                "哪些时间可以确认在等待？若另有 [4, 6) 等待 y 的记录，如何处理重叠？")
    verify = policy.verify_holder_waits
    if verify is None:
        raise ValueError("需要 LAB-386")
    parts = (ActivitySlice(0, 1, ()), ActivitySlice(1, 3, ("x",)), ActivitySlice(3, 6, ("x", "y")),
             ActivitySlice(6, 8, ("x",)), ActivitySlice(8, 10, ()))
    if case == "pool-wait-flow":
        if policy.trace_holder_activity is None:
            raise ValueError("需要 LAB-385")
        calls = (ExternalCall("A", "x", 1, 8), ExternalCall("A", "y", 3, 6))
        actual = policy.trace_holder_activity(Checkout("A", 0, 0, 10), (PoolSlice(0, 10, 1, 1),),
                                              1, PoolIncident(0, 10, 5, 10, 1, 10), calls)
        if actual != parts:
            raise ValueError("先核对并行调用覆盖的区间")
        parts = actual
    x = SyncWait("A", "x", 2, 5)
    waits = (x, SyncWait("B", "x", 1, 8), x)
    observed = verify("A", parts, waits)
    if observed != WaitEvidence(3, 4, 3, 0):
        raise ValueError("相同等待记录不可重复计时，其他请求的记录不能作为证据")
    lines = ("外部调用覆盖 7 ms，其中 3 ms 有同步等待证据，4 ms 仅有时间重叠。",)
    if case == "pool-wait-flow":
        return lines
    disputed = verify("A", parts, (*waits, SyncWait("A", "y", 4, 6)))
    if disputed != WaitEvidence(3, 3, 3, 1):
        raise ValueError("只有 [4, 5) 同时指向两个等待目标，不能把冲突扩大到整个调用")
    return (*lines, "新增等待记录后，[4, 5) 的 1 ms 存在冲突，单独列出核对。")


def coverage_scene(policy, case):
    if case == "pool-coverage-demo":
        return ("拥堵期间 A、B 分别有 6、4 ms 非查询持有时间。只核对了 A，确认其中 4 ms 在同步等待。",
                "模型按 4/6 宣称全池至少一半有等待证据。若 B 的记录尚未返回，能支持这一结论吗？")
    assess = policy.bound_wait_coverage
    if assess is None:
        raise ValueError("需要 LAB-387")
    holders = (HolderTime("A", 8, 2, 6), HolderTime("B", 8, 4, 4))
    a = WaitEvidence(4, 2, 0, 0)
    first = (("A", a), ("A", a))
    if assess(holders, first, 5000) != WaitCoverage("unknown", 10, 4, 8, ("B",)):
        raise ValueError("重复回执不能增加覆盖量，缺报请求仍在分母中")
    lines = ("全池非查询持有时间为 10 连接·毫秒，最终可确认 4 至 8，暂无法判断是否达到一半。",)
    if case == "pool-coverage-partial":
        return lines
    if policy.verify_holder_waits is None:
        raise ValueError("需要 LAB-386")
    parts = (ActivitySlice(0, 2, ("x",)), ActivitySlice(2, 4, ()))
    b = policy.verify_holder_waits("B", parts, (SyncWait("B", "x", 0, 1),))
    if b != WaitEvidence(1, 1, 2, 0):
        raise ValueError("B 只有 1 ms 获得同步等待证据")
    if assess(holders, (*first, ("B", b)), 5000) != WaitCoverage("met", 10, 5, 5):
        raise ValueError("恰好一半也达到目标")
    return (*lines, "B 的记录返回后可确认 5/10，达到一半。仍不能断言外部调用是拥堵的根因。")


def investigate_scene(policy, case):
    if case == "pool-probe-demo":
        return ("A、B、C 的非查询持有时间为 6、3、1 ms，补查分别花 3、1、1 点。",
                "目标为至少一半有等待证据，预算 5 点。按单位成本覆盖时长优先，首次补查超时。",
                "若随后确认 A 有 5 ms 在等待，还需要花最后一点查 C 吗？")
    if policy.investigate_waits is None:
        raise ValueError("需要 LAB-388")
    holders = tuple(HolderTime(key, n, 0, n) for key, n in (("A", 6), ("B", 3), ("C", 1)))
    initial = WaitCoverage("unknown", 10, 0, 10, ("A", "B", "C"))
    final = WaitCoverage("met", 10, 5, 9, ("B", "C"))
    evidence = WaitEvidence(5, 1, 0, 0)
    reports = (("A", evidence),)
    calls = []

    def fetch(key):
        calls.append(key)
        if key == "B":
            raise TimeoutError("B 超时")
        if key != "A":
            raise ValueError("已有结论，不再消耗最后一点")
        return evidence

    def sample(rows, known, target):
        if rows != holders or target != 5000 or known not in ((), reports):
            raise ValueError("超时不能当作已确认零等待")
        return final if known else initial

    assess = policy.bound_wait_coverage if case == "pool-probe-flow" else sample
    if assess is None:
        raise ValueError("需要 LAB-387")
    result = policy.investigate_waits(holders, (), 5000, {"A": 3, "B": 1, "C": 1}, 5, assess, fetch)
    if calls != ["B", "A"] or result != WaitInvestigation(final, 4, ("B", "A"), ("B",), reports):
        raise ValueError("检查补查顺序、超时计费和达到目标后的停止条件")
    return ("B 超时，A 确认等待 5 ms。全池有证据的时长范围为 5 至 9 连接·毫秒。",
            "已达到一半，花费 4 点，保留 1 点。B 和 C 仍缺报。")


def citation_scene(policy, case):
    if case == "pool-cite-demo":
        return ("A、B、C 的非查询持有时长分别为 5、3、2 ms，可确认同步等待分别为 1、1、2 ms。",
                "目标为至少一半有等待证据。若报告只能引用两份回执，哪两份足以证明未达标？",
                "只保留引用后，还能声称恰好确认了 4 ms 吗？")
    cite = policy.cite_wait_verdict
    if cite is None:
        raise ValueError("需要 LAB-389")
    rows = (HolderTime("A", 5, 0, 5), HolderTime("B", 3, 0, 3), HolderTime("C", 2, 0, 2))
    reports = (("C", WaitEvidence(2, 0, 0, 0)), ("B", WaitEvidence(1, 2, 0, 0)),
               ("A", WaitEvidence(1, 0, 4, 0)))
    proof = cite(rows, reports, 5000)
    if proof != WaitCitation("below", ("A", "B"), 2, 4):
        raise ValueError("只引用 A 和 B 后，C 的两毫秒必须按未知处理")
    if case == "pool-cite-flow":
        assess = policy.bound_wait_coverage
        if assess is None:
            raise ValueError("需要 LAB-387")
        selected = tuple(pair for pair in reports if pair[0] in proof.sources)
        if assess(rows, selected, 5000) != WaitCoverage("below", 10, 2, 4, ("C",)):
            raise ValueError("用引用回放时应保留完整分母")
        for key in proof.sources:
            reduced = tuple(pair for pair in selected if pair[0] != key)
            if assess(rows, reduced, 5000).verdict != "unknown":
                raise ValueError("删除任一必要引用后，结论应变为未知")
    return ("仅凭 A、B 可确认的范围为 2 至 4 连接·毫秒，低于全池 10 连接·毫秒的一半。",
            "这只能证明证据覆盖率不足，无法据此排除实际发生过同步等待。")


def play(policy, case):
    if case.startswith("pool-report-"):
        from .pool_report import report_scene
        return report_scene(policy, case)
    if case.startswith("pool-cite-"):
        return citation_scene(policy, case)
    if case.startswith("pool-probe-"):
        return investigate_scene(policy, case)
    if case.startswith("pool-coverage-"):
        return coverage_scene(policy, case)
    if case.startswith("pool-wait-"):
        return wait_scene(policy, case)
    if case.startswith("pool-activity-"):
        return activity_scene(policy, case)
    if case.startswith("pool-holder-"):
        return holder_scene(policy, case)
    if case.startswith("pool-alert-"):
        return alert_scene(policy, case)
    if case.startswith("pool-load-"):
        return load_scene(policy, case)
    sample = read_checkout()
    if case == "pool-time-demo":
        lines = ["req-7 在 0 ms 申请连接，800 ms 拿到，1000 ms 归还。"]
        for call in sample.calls:
            lines.append(f"{call.call_id} 调用区间 [{call.start}, {call.end}) ms")
        return (*lines, "模型说数据库执行 SQL 花了整整一秒。哪些时间能从这些记录中确认？")
    measure = policy.measure_checkout
    if measure is None:
        raise ValueError("需要 LAB-381")
    if case == "pool-time-invalid":
        overlap = QueryCall("q3", 825, 840)
        try:
            measure(replace(sample, calls=(*sample.calls, overlap)))
        except ValueError:
            return ("q1 和 q3 在串行连接上重叠，暂停使用这条轨迹。",)
        raise ValueError("不同调用编号的重叠区间不能当作重复上报")
    timing = measure(sample)
    if timing != PoolTiming(800, 200, 50, 150):
        raise ValueError("检查重复上报以及查询与持有时间的包含关系")
    timeout = measure(Checkout("req-8", 30, None, 530))
    if timeout != PoolTiming(500, 0, 0, 0):
        raise ValueError("申请超时的请求没有持有连接")
    return (f"req-7 等待 {timing.wait_ms} ms，持有 {timing.held_ms} ms。"
            f"持有期间查询调用占 {timing.query_ms} ms，其他时间占 {timing.outside_query_ms} ms。",
            f"req-8 等待 {timeout.wait_ms} ms 后超时，未拿到连接。")
