"""多调用流使用本地教学协议，模型与工具共享调用 ID。"""

from dataclasses import dataclass

from .dialogue import Call
from .runtime import Policies, SAMPLES


@dataclass(frozen=True)
class Part:
    slot: int
    kind: str
    text: str = ""


@dataclass(frozen=True)
class Proposal:
    key: str
    raw: str


PARTS = (Part(1, "open", "disk-2"), Part(0, "open", "logs-1"),
         Part(0, "data", '{"tool":"lo'), Part(1, "data", '{"tool":"disk",'),
         Part(1, "data", '"host":"db-a"}'), Part(1, "close"),
         Part(0, "data", 'gs","host":"db-a"}'), Part(0, "close"))
STREAMS = {"slots-full": PARTS, "slots-cut": PARTS[:-1],
           "slots-late": (*PARTS, Part(1, "data", " "))}
CASES = {case: (145,) for case in STREAMS}
CASES["slots-demo"] = ()
COSTS = {"logs": 2, "disk": 1, "status": 1}
FOREIGN = (*PARTS[:4], Part(1, "data", '"host":"db-b"}'), *PARTS[5:])
PLANS = {"slots-ready": (PARTS, 3), "slots-budget": (PARTS, 2), "slots-foreign": (FOREIGN, 3)}
CASES.update({case: (145, 146) for case in PLANS})


@dataclass(frozen=True)
class Packet:
    key: str
    seq: int
    kind: str
    text: str = ""


@dataclass(frozen=True)
class Answer:
    call: Call
    value: str | None
    error: str | None


REQUESTS = (Call("logs-1", "logs"), Call("disk-2", "disk"))
FINISH = {"packets-ok": "ok", "packets-timeout": "timeout", "packets-gap": "gap",
          "packets-conflict": "conflict"}
CASES.update({case: (147,) for case in FINISH})
TURNS = {"multi-ok": (PARTS, 3, "ok"), "multi-partial": (PARTS, 3, "timeout"),
         "multi-cut": (PARTS[:-1], 3, "ok"), "multi-denied": (FOREIGN, 3, "ok"),
         "multi-gap": (PARTS, 3, "gap"), "multi-conflict": (PARTS, 3, "conflict")}
CASES.update({case: (145, 146, 147, 148) for case in TURNS})
GAPS = {"gaps-one": "gap", "gaps-full": "ok", "gaps-sparse": "sparse", "gaps-open": "open"}
CASES.update({case: (149,) for case in GAPS})
CASES["gaps-replay"] = (147, 149)
REPAIRS = {"repair-both": (2, "ok"), "repair-tight": (1, "ok"),
           "repair-empty": (2, "empty"), "repair-foreign": (2, "foreign")}
CASES.update({case: (147, 149, 150) for case in REPAIRS})
SHARED = {"repair-all": (3, False), "repair-over": (2, False), "repair-wait": (3, True)}
CASES.update({case: (147, 149, 150, 151) for case in SHARED})
LATE = {"late-middle": (2, 4, 2), "late-complete": (5, 4, 1, 2, 3),
        "late-edges": (0, 1, 5, 6)}
CASES.update({case: (152,) for case in LATE})
CASES["repair-late"] = (147, 149, 150, 151, 152)
SETTLEMENTS = ("settle-overlap", "settle-late", "settle-missing", "settle-conflict")
CASES.update({case: (153,) for case in SETTLEMENTS})
RETRY_CASES = {"retry-tail": (2, "tail"), "retry-stall": (3, "stall"),
               "retry-limit": (1, "tail"), "retry-arrival": (2, "arrival")}
CASES.update({case: (153, 154) for case in RETRY_CASES})
ORIGINS = ("origin-split", "origin-overlap", "origin-repeat")
CASES.update({case: (155,) for case in ORIGINS})
CASES["origin-replay"] = (153, 155)


@dataclass(frozen=True)
class Settlement:
    billed: int
    redundant: int
    missing: tuple[int, ...]
    merged: tuple[Packet, ...]


def provenance(policy, case):
    if policy.packet_origins is None:
        raise ValueError("需要 LAB-155")
    source = packets(REQUESTS, "ok")
    a, b = source[0], source[4]
    live, stored = {
        "origin-split": ((a,), (b,)),
        "origin-overlap": ((a,), (b, a)),
        "origin-repeat": ((b, a, b), ()),
        "origin-replay": ((a,), (b, a, a)),
    }[case]
    merged = (a, b)
    if case == "origin-replay":
        if policy.settle_repair is None:
            raise ValueError("需要 LAB-153")
        result = policy.settle_repair(a.key, (0, 1), live, stored)
        if not isinstance(result, Settlement) or result.missing or result.merged != merged:
            raise ValueError("需要完整结算后才能标记来源")
        merged = result.merged
    spans = policy.packet_origins(merged, live, stored)
    if not isinstance(spans, tuple):
        raise ValueError("需要来源区间元组")
    lines = []
    for span in spans:
        if not isinstance(span, tuple) or len(span) != 3:
            raise ValueError("每段应包含起点、终点和来源")
        start, end, origin = span
        if type(start) is not int or type(end) is not int or origin not in ("live", "archive", "both"):
            raise ValueError("无效的来源区间")
        lines.append(f"[{start},{end}) {origin}")
    return tuple(lines)


def retry_replay(policy, limit, mode):
    if policy.retry_missing is None or policy.settle_repair is None:
        raise ValueError("需要 LAB-153、154")
    source = packets(REQUESTS, "ok")
    first, second = source[0], source[4]
    requests, arrivals, archive = [], [], []

    def fetch(wanted):
        if len(requests) >= limit or (requests and mode == "stall") or wanted != ((0, 1) if not requests else (1,)):
            raise ValueError("只能重取缺失位置，且不得超过轮数限制")
        requests.append(wanted)
        if mode == "stall":
            return (), ()
        if len(requests) == 1:
            return (), (first,)
        return ((second,), ()) if mode == "arrival" else ((), (second,))

    def reconcile(late, fetched):
        arrivals.extend(late)
        archive.extend(fetched)
        return policy.settle_repair(first.key, (0, 1), tuple(arrivals), tuple(archive))

    result = policy.retry_missing((0, 1), limit, fetch, reconcile)
    if not isinstance(result, Settlement):
        raise ValueError("应保留最后一次结算")
    if result.missing and result.merged:
        raise ValueError("不能交付不完整的日志")
    if not result.missing and result.merged != (first, second):
        raise ValueError("完整日志与归档内容不符")
    return (f"rounds={len(requests)} billed={result.billed} missing={result.missing}",
            "stopped" if result.missing else "logs=" + "".join(p.text for p in result.merged))


def settle_replay(policy, case):
    if policy.settle_repair is None:
        raise ValueError("需要 LAB-153")
    source = packets(REQUESTS, "ok")
    first, second = source[0], source[4]
    arrivals, archive = {
        "settle-overlap": ((first,), (second, first, first)),
        "settle-late": ((second, first), ()),
        "settle-missing": ((), (first,)),
        "settle-conflict": ((first,), (second, Packet(first.key, 0, "data", "changed"))),
    }[case]
    result = policy.settle_repair(first.key, (0, 1), arrivals, archive)
    if not isinstance(result, Settlement):
        raise ValueError("需要 Settlement 结算结果")
    line = f"billed={result.billed} redundant={result.redundant} missing={result.missing}"
    if result.missing:
        if result.merged:
            raise ValueError("仍缺包时不能交付部分数据")
        return (line, "stopped")
    if result.merged != (first, second):
        raise ValueError("归并结果与原始数据不符")
    return (line, "logs=" + "".join(p.text for p in result.merged))


def revise(policy, spans, arrivals):
    if policy.revise_gaps is None:
        raise ValueError("需要 LAB-152")
    remaining = policy.revise_gaps(spans, arrivals)
    if (not isinstance(remaining, tuple) or any(not isinstance(s, tuple) or len(s) != 2
            or any(type(i) is not int for i in s) or not 0 <= s[0] < s[1] for s in remaining)
            or any(left[1] >= right[0] for left, right in zip(remaining, remaining[1:]))):
        raise ValueError("需要按序排列、互不相邻的缺口区间")
    return remaining


def shared_repair(policy, budget, missing_end, late=False):
    if any(fn is None for fn in (policy.packet_gaps, policy.repair_plan,
                                 policy.repair_packets, policy.fold_packets)):
        raise ValueError("需要 LAB-147、149、150、151")
    archive = packets(REQUESTS, "ok")
    damaged = tuple(p for p in archive if p.kind == "done" and
                    not (missing_end and p.key == REQUESTS[1].key))
    keys = tuple(c.key for c in REQUESTS)
    gaps = {k: policy.packet_gaps(tuple(p for p in damaged if p.key == k)) for k in reversed(keys)}
    if late:
        arrivals = (archive[0], archive[-1])
        gaps[keys[0]] = revise(policy, gaps[keys[0]], tuple(p.seq for p in arrivals))
        damaged += arrivals
    plan_rows = policy.repair_plan(keys, gaps.copy(), budget)
    if plan_rows is None:
        return ("archive_reads=0 tool_retries=0", "stopped")
    log_cost = 1 if late else 2
    if missing_end or budget < log_cost + 1 or plan_rows != ((keys[0], log_cost), (keys[1], 1)):
        raise ValueError("整批补包计划未通过校验")
    restored, reads = [], []
    for key, quota in plan_rows:
        offset = 1 if late and key == keys[0] else 0

        def fetch(request_key, start, end):
            if request_key != key or (start, end) != (offset, offset + quota) or key in reads:
                raise ValueError("档案请求与本次分配不符")
            reads.append(key)
            return tuple(p for p in archive if p.key == key and start <= p.seq < end)

        items = policy.repair_packets(key, gaps[key], quota, fetch)
        if items is None:
            return (f"archive_reads={len(reads)} tool_retries=0", "stopped")
        expected = tuple(sorted({p for p in archive if p.key == key and p.kind == "data" and p.seq >= offset},
                                key=lambda p: p.seq))
        if key not in reads or items != expected:
            raise ValueError("补包与归档内容不一致")
        restored.extend(items)
    results = answers(policy, REQUESTS, damaged + tuple(restored))
    return (f"archive_reads={len(reads)} tool_retries=0", *(f"{a.call.key}={a.value}" for a in results))


def repair(policy, budget, mode):
    if policy.packet_gaps is None or policy.repair_packets is None or policy.fold_packets is None:
        raise ValueError("需要 LAB-147、149、150")
    archive = packets(REQUESTS, "ok")
    damaged = tuple(p for p in archive if p.key != REQUESTS[0].key or p.kind == "done")
    requests = []

    def fetch(key, start, end):
        if not (key == REQUESTS[0].key and 0 <= start < end <= 2 and end - start <= budget):
            raise ValueError("补包请求越界")
        requests.append((key, start, end))
        if len(requests) > 1:
            raise ValueError("此场景只需读取一次日志档案")
        if mode == "empty":
            return ()
        if mode == "foreign":
            return (archive[2], archive[4])
        return tuple(p for p in archive if p.key == key and start <= p.seq < end)

    log = tuple(p for p in damaged if p.key == REQUESTS[0].key)
    spans = policy.packet_gaps(log)
    if spans != ((0, 2),):
        raise ValueError("应定位到两个缺失的日志包")
    recovered = policy.repair_packets(REQUESTS[0].key, spans, budget, fetch)
    line = f"archive_reads={len(requests)} tool_retries=0"
    if recovered is None:
        return (line, "stopped")
    if requests != [(REQUESTS[0].key, 0, 2)] or mode != "ok" or recovered != (archive[0], archive[4]):
        raise ValueError("补包结果与档案不符")
    items = answers(policy, REQUESTS, damaged + recovered)
    return (line, *(f"{a.call.key}={a.value}" for a in items))


def inspect_gaps(policy, case):
    if policy.packet_gaps is None:
        raise ValueError("需要 LAB-149")
    mode = GAPS.get(case, "gap")
    key = REQUESTS[0].key
    stream = tuple(p for p in packets(REQUESTS, mode) if p.key == key)
    if mode == "sparse":
        stream = (Packet(key, 10**9, "done"), Packet(key, 3, "data", "x"))
    elif mode == "open":
        stream = stream[:1]
    spans = policy.packet_gaps(stream)
    if spans is None:
        return ("waiting for terminal packet",)
    if (not isinstance(spans, tuple) or any(not isinstance(s, tuple) or len(s) != 2 or
            any(type(i) is not int for i in s) or not 0 <= s[0] < s[1] for s in spans)):
        raise ValueError("需要缺包区间元组")
    line = "missing=" + (",".join(f"[{a},{b})" for a, b in spans) or "none")
    if case != "gaps-replay":
        return (line,)
    if spans != ((1, 2),):
        raise ValueError("请先准确定位缺包")
    archive = packets(REQUESTS, "ok")
    restored = tuple(p for p in archive if p.key == key and p.seq == spans[0][0])
    items = answers(policy, REQUESTS, packets(REQUESTS, "gap") + restored)
    return (line, f"restored={len(restored)} tool_retries=0", *(f"{a.call.key}={a.value}" for a in items))


def turn(policy, parts, budget, mode):
    if any(fn is None for fn in (policy.collect_slots, policy.preflight_calls,
                                 policy.fold_packets, policy.multi_turn)):
        raise ValueError("需要 LAB-145 至 148")
    actions = []
    state = {}

    def prepare():
        actions.append("prepare")
        calls = plan(policy, parts, budget)
        if calls != REQUESTS or parts != PARTS:
            raise ValueError("演练脚本未授权这批调用")
        state["calls"] = calls
        return calls

    def dispatch(calls):
        if "calls" not in state or state["calls"] != calls or "stream" in state:
            raise ValueError("只能执行预检通过的计划一次")
        actions.append("dispatch")
        state["stream"] = packets(calls, mode)
        return state["stream"]

    def settle(calls, stream):
        if "stream" not in state or calls != state["calls"] or stream != state["stream"]:
            raise ValueError("回包来源不匹配")
        actions.append("settle")
        state["answers"] = answers(policy, calls, stream)
        return state["answers"]

    def resume(items):
        if "answers" not in state or items != state["answers"] or "report" in state:
            raise ValueError("只能交付完整结果一次")
        actions.append("resume")
        log, disk = items
        if disk.error or disk.value != "100%":
            raise ValueError("磁盘样本不符")
        if log.error == "timeout":
            report = "磁盘使用率 100%，日志超时，无法核实空间告警。"
        elif log.value == "no space":
            report = "磁盘使用率 100%，日志出现空间不足告警。"
        else:
            raise ValueError("日志样本不符")
        state["report"] = report
        return report

    result = policy.multi_turn(prepare, dispatch, settle, resume)
    if result != state.get("report"):
        raise ValueError("不得自行生成或替换模型报告")
    return (" -> ".join(actions), f"tools={len(REQUESTS) * actions.count('dispatch')} "
            f"model={actions.count('resume')}", result if result is not None else "stopped")


def packets(calls, mode):
    log, disk = calls
    first = Packet(log.key, 0, "data", SAMPLES[log.tool][:3])
    last = Packet(log.key, 1, "data", SAMPLES[log.tool][3:])
    tail = (Packet(log.key, 2, "done"), last, first)
    if mode == "timeout":
        tail = (Packet(log.key, 1, "error", "timeout"),)
    elif mode == "gap":
        tail = (Packet(log.key, 2, "done"),)
    elif mode == "conflict":
        tail = (*tail, Packet(log.key, 1, "data", "changed"))
    return (first, Packet(disk.key, 1, "done"), Packet(disk.key, 0, "data", SAMPLES[disk.tool]), *tail)


def answers(policy, calls, stream):
    if policy.fold_packets is None:
        raise ValueError("需要 LAB-147")
    items = policy.fold_packets(calls, stream)
    if (not isinstance(items, tuple) or any(not isinstance(a, Answer) for a in items)
            or tuple(a.call for a in items) != calls):
        raise ValueError("必须按计划返回每个调用的终态")
    for item in items:
        if item.error is None and type(item.value) is str:
            continue
        if item.value is not None or type(item.error) is not str or not item.error:
            raise ValueError("结果必须为成功值或错误码")
    return items


def plan(policy, parts, budget):
    if policy.preflight_calls is None:
        raise ValueError("需要 LAB-146")
    proposals = collect(policy, parts)
    calls = policy.preflight_calls(proposals, "db-a", COSTS.copy(), budget)
    if (not isinstance(calls, tuple) or any(not isinstance(c, Call) or c.tool not in COSTS for c in calls)
            or tuple(c.key for c in calls) != tuple(p.key for p in proposals)
            or sum(COSTS[c.tool] for c in calls) > budget):
        raise ValueError("调用计划不完整、越权或超出预算")
    return calls


def collect(policy, parts):
    if policy.collect_slots is None:
        raise ValueError("需要 LAB-145")
    result = policy.collect_slots(iter(parts), 64)
    if not isinstance(result, tuple) or not result or any(not isinstance(p, Proposal) for p in result):
        raise ValueError("需要非空提议元组")
    return result


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case in ORIGINS or case == "origin-replay":
        return provenance(policy, case)
    if case in RETRY_CASES:
        return retry_replay(policy, *RETRY_CASES[case])
    if case in SETTLEMENTS:
        return settle_replay(policy, case)
    if case in LATE:
        remaining = revise(policy, ((1, 6),), LATE[case])
        return ("missing=" + (",".join(f"[{a},{b})" for a, b in remaining) or "none"),)
    if case == "repair-late":
        return shared_repair(policy, 2, False, late=True)
    if case in SHARED:
        return shared_repair(policy, *SHARED[case])
    if case in REPAIRS:
        return repair(policy, *REPAIRS[case])
    if case in GAPS or case == "gaps-replay":
        return inspect_gaps(policy, case)
    if case in TURNS:
        return turn(policy, *TURNS[case])
    if case in FINISH:
        items = answers(policy, REQUESTS, packets(REQUESTS, FINISH[case]))
        return tuple(f"{a.call.key} value={a.value!r} error={a.error!r}" for a in items)
    if case in PLANS:
        calls = plan(policy, *PLANS[case])
        return tuple(f"{c.key} {c.tool} cost={COSTS[c.tool]}" for c in calls)
    if case == "slots-demo":
        return tuple(f"slot={p.slot} {p.kind} {p.text}".rstrip() for p in PARTS)
    return tuple(f"{p.key} {p.raw}" for p in collect(policy, STREAMS[case]))
