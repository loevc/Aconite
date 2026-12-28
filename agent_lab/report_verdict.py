"""综合演练：从原始报告入库到生成有依据的只读答复。"""

import sqlite3
from contextlib import closing
from dataclasses import dataclass, replace
from types import MappingProxyType

from .memory import Citation
from .page_inbox import inbox
from .read_receiver import SENT, create_receiver, query_open, receive_once, render_lines, store_grant


@dataclass(frozen=True)
class Finding:
    trace: str
    origin: str
    kind: str


@dataclass(frozen=True)
class Report:
    alias: str
    finding: Finding
    text: str

    @property
    def ticket(self):
        return replace(SENT, key=("case-300", self.alias), mark=replace(SENT.mark, delivery=self.alias))


TIMEOUT = Report("A", Finding("t7", "client", "timeout"), "连接超时")
DROP = Report("B", Finding("t7", "gateway", "drop"), "网关记录到丢包")
RULE = Report("C", Finding("t7", "audit", "rule"), "策略审计记录到拒绝规则命中")
COPY = Report("D", Finding("t7", "gateway", "rule"), "网关导出的规则命中记录")
PASS = Report("E", Finding("t7", "probe", "pass"), "探针记录到同次请求通过")
OLD = Report("F", Finding("t6", "audit", "rule"), "上次请求命中拒绝规则")
SCENES = {
    "trace-proof-symptom": ((TIMEOUT,), ("symptom", (1,))),
    "trace-proof-copy": ((DROP, COPY, TIMEOUT), ("symptom", (3,))),
    "trace-proof-old": ((DROP, OLD), ("insufficient", ())),
    "trace-proof-conflict": ((TIMEOUT, RULE, DROP, PASS), ("conflict", (3, 4))),
    "trace-proof-revoked": ((TIMEOUT, DROP, RULE), None),
    "trace-proof-flow": ((TIMEOUT, COPY, DROP, RULE), ("supported", (3, 4))),
}
CASES = {"trace-proof-demo": (), **{name: (297, 298, 299, 300) for name in SCENES}}
ANSWERS = {
    "supported": "独立的丢包和规则记录支持策略拦截这一解释，仍需核对实际配置。",
    "symptom": "已观察到连接超时，现有证据不足以归因于策略拦截。",
    "conflict": "同次请求的丢包与通过记录互相矛盾，请先核对采集点。",
    "insufficient": "本次请求缺少可相互印证的记录，暂不归因。",
}


@dataclass(frozen=True)
class Check:
    name: str
    target: Finding
    cost: int
    allowed: bool = True
    read_only: bool = True


GATEWAY = Check("gateway-log", DROP.finding, 1)
MIRROR = Check("gateway-rules", COPY.finding, 1)
AUDIT = Check("audit-log", RULE.finding, 5)
PROBE = Check("probe-log", Finding("t7", "probe", "drop"), 2)
OPTIONS = (GATEWAY, MIRROR, AUDIT, PROBE,
           Check("old-audit", OLD.finding, 1),
           replace(AUDIT, name="restricted", cost=1, allowed=False),
           replace(AUDIT, name="restart", cost=1, read_only=False))
PLANS = {
    # 上一轮报告、可信候选、剩余预算、期望计划
    "trace-plan-pair": ("trace-proof-symptom", OPTIONS, 3, ("gateway-rules", "probe-log")),
    "trace-plan-tight": ("trace-proof-symptom", OPTIONS, 2, ()),
    "trace-plan-reuse": ("trace-proof-copy", OPTIONS, 2, ("probe-log",)),
    "trace-plan-restrict": ("trace-proof-old", OPTIONS, 1, ()),
    "trace-plan-stop": ("trace-proof-conflict", OPTIONS, 9, ()),
    "trace-plan-flow": ("trace-proof-copy", OPTIONS, 3, ("probe-log",)),
}
CASES["trace-plan-demo"] = ()
CASES.update({case: (301,) for case in PLANS})
CASES["trace-plan-flow"] = (300, 301)


def plan_scene(policy, case):
    if case == "trace-plan-demo":
        return ("只有连接超时记录。预算 3，网关丢包日志和网关规则日志各花 1，独立探针的丢包日志花 2。",
                "两项最便宜的检查都来自网关。怎样安排才能核对两个独立来源？")
    if policy.plan_evidence is None:
        raise ValueError("需要 LAB-301")
    previous, options, budget, expected = PLANS[case]
    reports, (label, _) = SCENES[previous]
    findings = tuple(r.finding for r in reports)
    if case == "trace-plan-flow":
        if policy.weigh_reports is None:
            raise ValueError("需要 LAB-300")
        verdict = policy.weigh_reports("t7", findings)
        if verdict != SCENES[previous][1]:
            raise ValueError("请先核对同源证据的归因")
        label = verdict[0]
    chosen = policy.plan_evidence("t7", label, findings, options, budget)
    if type(chosen) is not tuple or chosen != expected:
        raise ValueError("请核对权限、来源独立性、预算与最优组合")
    trace = [ANSWERS[label]]
    if not chosen:
        return (*trace, "不安排补查，保留本轮结论。")
    cost = sum(c.cost for c in options if c.name in chosen)
    trace.append(f"建议只读检查 {', '.join(chosen)}，预计消耗 {cost}/{budget}。")
    if case == "trace-plan-flow":
        # 场景单独提供实际回执，绝不把候选的 target 当成已观察到的事实。
        observed = Finding("t7", "probe", "pass")
        updated = policy.weigh_reports("t7", (*findings, observed))
        if updated != ("conflict", (1, 4)):
            raise ValueError("实际回执与预期不同，须保留反证")
        trace.extend(("模拟回执：探针记录到请求通过。", ANSWERS[updated[0]]))
    return tuple(trace)


@dataclass(frozen=True)
class Investigation:
    verdict: tuple[str, tuple[int, ...]]
    findings: tuple[Finding, ...]
    attempts: tuple[str, ...]
    remaining: int


# 每个剧本给出实际工具回执和最终答案，None 表示工具超时。
RUNS = {
    "trace-run-confirm": (3, ((MIRROR, MIRROR.target), (PROBE, PROBE.target)), ("supported", (3, 2))),
    "trace-run-pass": (3, ((MIRROR, Finding("t7", "gateway", "pass")),), ("symptom", (1,))),
    "trace-run-timeout": (3, ((MIRROR, None),), ("symptom", (1,))),
    "trace-run-fallback": (7, ((MIRROR, None), (AUDIT, AUDIT.target), (GATEWAY, GATEWAY.target)),
                           ("supported", (3, 2))),
}
CASES["trace-run-demo"] = ()
CASES.update({case: (300, 301, 302) for case in RUNS})


def run_scene(policy, case, resolve=None):
    if case == "trace-run-demo":
        return ("计划先查网关规则，再查独立探针。网关查询消耗 1 个单位后超时，尚未得到规则记录。",
                "若总预算分别是 3 和 7，原计划的第二项还有必要执行吗？")
    if policy.run_evidence is None or policy.weigh_reports is None or policy.plan_evidence is None:
        raise ValueError("需要 LAB-300 至 LAB-302")
    budget, script, final = RUNS[case]
    history = [TIMEOUT.finding]
    attempts = []
    trace = []
    remaining = budget
    events = []

    def weigh(request, findings):
        if request != "t7" or findings != tuple(history):
            raise ValueError("归因只能使用本次实际收到的证据")
        events.append("weigh")
        return policy.weigh_reports(request, findings)

    def plan(request, label, findings, options, left):
        available = tuple(c for c in OPTIONS if c.name not in attempts)
        if (request, label, findings, options, left) != ("t7", "symptom", tuple(history), available, remaining):
            raise ValueError("重规划必须更新已尝试清单、证据和余额")
        events.append("plan")
        names = policy.plan_evidence(request, label, findings, options, left)
        trace.append(f"余额 {left}，建议 {names or '停止'}")
        return names

    def execute(check):
        nonlocal remaining
        if len(attempts) >= len(script) or check != script[len(attempts)][0]:
            raise ValueError("未按当前计划执行，或尝试了多余的检查")
        events.append("execute")
        observed = script[len(attempts)][1]
        attempts.append(check.name)
        remaining -= check.cost
        if resolve is not None:
            actual = resolve(check, len(attempts))
            if actual != observed:
                raise ValueError("回执核验结果与本轮实际证据不一致")
            observed = actual
        if observed is None:
            trace.append(f"{check.name} 超时，仍计费 {check.cost}")
            raise TimeoutError(check.name)
        history.append(observed)
        trace.append(f"{check.name} 实际返回 {observed.kind}")
        return observed

    result = policy.run_evidence("t7", tuple(history), OPTIONS, budget, weigh, plan, execute)
    expected = Investigation(final, tuple(history), tuple(c.name for c, _ in script), remaining)
    order = ["weigh", "plan", "execute"] * len(script) + ["weigh"]
    if final[0] == "symptom":
        order.append("plan")
    if result != expected or type(result.remaining) is not int or events != order:
        raise ValueError("检查轮次、实际回执、最终归因或余额不一致")
    return (*trace, ANSWERS[final[0]], f"剩余预算 {remaining}，已尝试 {len(attempts)} 项。")


@dataclass(frozen=True)
class EvidenceReply:
    attempt: str
    tool: str
    arrived: int
    revision: int
    finding: Finding | None


FIRST = EvidenceReply("job-1", MIRROR.name, 11, 1, MIRROR.target)
CORRECTED = replace(FIRST, revision=2, arrived=13, finding=replace(MIRROR.target, kind="pass"))
WITHDRAWN = replace(CORRECTED, finding=None)
REPLIES = {
    "trace-reply-reorder": ((CORRECTED, FIRST, replace(CORRECTED, arrived=14)), CORRECTED.finding),
    "trace-reply-deadline": ((FIRST, replace(CORRECTED, arrived=15)), FIRST.finding),
    "trace-reply-withdraw": ((WITHDRAWN, FIRST), None),
    "trace-reply-foreign": ((replace(FIRST, attempt="job-0"), replace(FIRST, tool=PROBE.name)), None),
    "trace-reply-conflict": ((FIRST, CORRECTED, WITHDRAWN), "conflict"),
}
CASES.update({case: (303,) for case in REPLIES})
CASES.update({"trace-reply-demo": (), "trace-reply-flow": (300, 301, 302, 303),
              "trace-reply-stop": (300, 301, 302, 303)})


def reply_scene(policy, case):
    if case == "trace-reply-demo":
        return ("网关先发 v1 规则命中，再发 v2 更正为通过。网络先送达 v2，随后送达 v1。",
                "若 v2 在截止时刻才到达，Agent 本轮应采用哪个版本？")
    reconcile = policy.reconcile_evidence
    if reconcile is None:
        raise ValueError("需要 LAB-303")
    if case in ("trace-reply-flow", "trace-reply-stop"):
        stop = case == "trace-reply-stop"
        batches = ((CORRECTED, FIRST),) if stop else (
            (replace(CORRECTED, arrived=15), FIRST, FIRST),
            (replace(CORRECTED, arrived=21), EvidenceReply("job-2", PROBE.name, 23, 1, PROBE.target)),
        )
        calls = []

        def resolve(check, index):
            start = index * 10
            calls.append(check.name)
            return reconcile(f"job-{index}", check, start, start + 5, batches[index - 1])

        lines = run_scene(policy, "trace-run-pass" if stop else "trace-run-confirm", resolve)
        if len(calls) != len(batches):
            raise ValueError("每次执行都要核验自己的回执")
        return lines

    batch, expected = REPLIES[case]
    result = reconcile("job-1", MIRROR, 10, 15, batch)
    if result != expected:
        raise ValueError("请核对调用身份、时间窗口和最高修订号")
    if result == "conflict":
        return ("最高版本的回执冲突，暂停归因。",)
    if result is None:
        return ("本轮没有可用证据。",)
    return (f"本轮采用 {result.origin} 的 {result.kind} 记录。",)


@dataclass(frozen=True)
class AttemptResult:
    matched: bool
    outcome: Finding | str | None


@dataclass(frozen=True)
class RetryResult:
    status: str
    finding: Finding | None
    remaining: int
    starts: tuple[int, ...]


def inspect_window(reconcile, attempt, check, start, end, replies):
    # LAB-303 的 None 既可能是撤回，也可能是没有本次调用的回执。
    matched = any(r.attempt == attempt and r.tool == check.name and start <= r.arrived < end for r in replies)
    outcome = reconcile(attempt, check, start, end, replies)
    if not matched and outcome is not None:
        raise ValueError("没有匹配回执却返回了内容")
    return AttemptResult(matched, outcome)


LATE = replace(FIRST, arrived=15)
SECOND = replace(CORRECTED, attempt="job-2", arrived=17)
RECOVERY = ((LATE,), (replace(FIRST, arrived=16, revision=99), SECOND))
RETRIES = {
    # 初始预算、总截止时刻、各轮原始回执、期望结果。每轮宽 5，最多额外重试两次。
    "trace-retry-recover": (3, 30, RECOVERY, RetryResult("ok", SECOND.finding, 1, (10, 16))),
    "trace-retry-budget": (1, 30, ((LATE,),), RetryResult("budget", None, 0, (10,))),
    "trace-retry-deadline": (3, 20, ((LATE,),), RetryResult("deadline", None, 2, (10,))),
    "trace-retry-withdraw": (3, 30, ((FIRST, WITHDRAWN),), RetryResult("withdrawn", None, 2, (10,))),
    "trace-retry-conflict": (3, 30, ((CORRECTED, WITHDRAWN),), RetryResult("conflict", None, 2, (10,))),
    "trace-retry-exhaust": (3, 30, ((), (), ()), RetryResult("exhausted", None, 0, (10, 16, 23))),
}
CASES["trace-retry-demo"] = ()
CASES.update({case: (303, 304) for case in RETRIES})


def retry_scene(policy, case):
    if case == "trace-retry-demo":
        return ("第一次调用窗口为 [10, 15)，唯一回执在 15 到达。另一组实验在 13 收到明确撤回。",
                "两组的 LAB-303 结果都是 None。哪一组值得再花一次预算？")
    if policy.retry_evidence is None or policy.reconcile_evidence is None:
        raise ValueError("需要 LAB-303 和 LAB-304")
    budget, deadline, batches, expected = RETRIES[case]
    starts = []
    trace = []

    def exchange(index, start, end):
        i = len(starts)
        if (i >= len(batches) or any(type(x) is not int for x in (index, start, end))
                or (index, start, end) != (i + 1, expected.starts[i], expected.starts[i] + 5)):
            raise ValueError("检查尝试序号、退避间隔和完整接收窗口")
        starts.append(start)
        attempt = f"job-{index}"
        result = inspect_window(policy.reconcile_evidence, attempt, MIRROR, start, end, batches[i])
        trace.append(f"{attempt} [{start}, {end})，匹配回执 {result.matched}，余额 {budget - index}")
        return result

    result = policy.retry_evidence(MIRROR, budget, 2, 10, deadline, 5, exchange)
    if not isinstance(result, RetryResult) or result != expected or tuple(starts) != expected.starts:
        raise ValueError("实际调用、预算或停止原因不一致")
    detail = f"，实际证据 {result.finding.kind}" if result.finding else ""
    return (*trace, f"结束 {result.status}{detail}")


@dataclass(frozen=True)
class StepResult:
    status: str
    finding: Finding | None
    remaining: int
    next_start: int


# 总预算、总截止时刻、第一项应获得的局部限额、第一项结算结果。
RESERVATIONS = {
    "trace-reserve-budget": (3, 26, (1, 21), StepResult("budget", None, 2, 15)),
    "trace-reserve-time": (4, 25, (2, 20), StepResult("deadline", None, 3, 15)),
    "trace-reserve-short": (4, 19, None, StepResult("deadline", None, 4, 10)),
    "trace-reserve-retry": (4, 26, (2, 21), StepResult("ok", MIRROR.target, 2, 21)),
}
CASES["trace-reserve-demo"] = ()
CASES.update({case: (304, 305) for case in RESERVATIONS})
CASES["trace-reserve-flow"] = (300, 301, 303, 304, 305)


def reserve_scene(policy, case):
    if case == "trace-reserve-demo":
        return ("网关每次花 1，探针每次花 2。两项各需要 5 刻，总预算 4，从第 10 刻到第 25 刻。",
                "网关首次无响应，退避 1 刻后重试。若还要留出探针窗口，最迟何时结束网关检查？")
    flow = case == "trace-reserve-flow"
    if policy.reserve_evidence is None or policy.retry_evidence is None:
        raise ValueError("需要 LAB-304 和 LAB-305")
    if flow and any(h is None for h in (policy.weigh_reports, policy.plan_evidence, policy.reconcile_evidence)):
        raise ValueError("联练还需要 LAB-300、301、303")
    budget, deadline, limits, expected = RESERVATIONS["trace-reserve-retry" if flow else case]
    trace = []
    history = (TIMEOUT.finding,)
    available = OPTIONS

    def replan(left, names):
        verdict = policy.weigh_reports("t7", history)
        if verdict != ("symptom", (1,)):
            raise ValueError("补查前应保留超时现象")
        planned = policy.plan_evidence("t7", verdict[0], history, available, left)
        if planned != names:
            raise ValueError("补查计划与实际余额不一致")
        trace.append(f"本轮计划 {', '.join(planned)}")
        return tuple(next(c for c in available if c.name == name) for name in planned)

    def step(plan, left, now, cap, outcome, windows):
        calls = []
        starts = []

        def run_head(check, funds, start, cutoff, width):
            if calls or cap is None or check != plan[0] or (funds, cutoff) != cap or (start, width) != (now, 5):
                raise ValueError("只给首项分配扣除预留后的费用和时间")
            calls.append(check.name)

            def exchange(index, opened, end):
                if (index != len(starts) + 1 or index > len(windows)
                        or opened != windows[index - 1] or end != opened + width):
                    raise ValueError("实际尝试窗口不符合预期")
                starts.append(opened)
                attempt = f"{check.name}-{index}"
                trace.append(f"{attempt} [{opened}, {end})")
                silent = check == MIRROR and index == 1
                if flow:
                    replies = () if silent else (EvidenceReply(attempt, check.name, opened + 1, 1, check.target),)
                    return inspect_window(policy.reconcile_evidence, attempt, check, opened, end, replies)
                return AttemptResult(not silent, None if silent else check.target)

            return policy.retry_evidence(check, funds, 2, start, cutoff, width, exchange)

        result = policy.reserve_evidence(plan, left, now, deadline, 5, run_head)
        if result != outcome or tuple(starts) != windows or len(calls) != int(cap is not None):
            raise ValueError("首项结算与实际尝试不一致")
        trace.append(f"{result.status}，全局余额 {result.remaining}，当前时刻 {result.next_start}")
        return result

    plan = replan(budget, (MIRROR.name, PROBE.name)) if flow else (MIRROR, PROBE)
    windows = () if limits is None else ((10, 16) if expected.status == "ok" else (10,))
    first = step(plan, budget, 10, limits, expected, windows)
    if flow:
        history += (first.finding,)
        available = tuple(c for c in available if c != plan[0])
        fresh = replan(first.remaining, (PROBE.name,))
        second = step(fresh, first.remaining, first.next_start, (2, 26), StepResult("ok", PROBE.target, 0, 26), (21,))
        final = policy.weigh_reports("t7", (*history, second.finding))
        if final != ("supported", (3, 2)):
            raise ValueError("只有两份实际回执可以支撑归因")
        trace.append(ANSWERS[final[0]])
    return tuple(trace)


@dataclass(frozen=True)
class Schedule:
    reason: str
    verdict: tuple[str, tuple[int, ...]]
    findings: tuple[Finding, ...]
    attempted: tuple[str, ...]
    remaining: int
    now: int


SCHEDULES = {
    # 预算、截止时刻、网关的回执剧本、预期已启动工具、余额、结束时刻、停止原因
    "trace-schedule-short": (4, 19, "silent", (), 4, 10, "deadline"),
    "trace-schedule-tight": (3, 30, "silent", (MIRROR,), 2, 15, "no-plan"),
    "trace-schedule-clash": (7, 35, "conflict", (MIRROR,), 6, 15, "review"),
    "trace-schedule-switch": (7, 35, "withdraw", (MIRROR, AUDIT, GATEWAY), 0, 25, "supported"),
    "trace-schedule-flow": (4, 26, "retry", (MIRROR, PROBE), 0, 26, "supported"),
}
CASES["trace-schedule-demo"] = ()
CASES.update({name: (300, 301, 303, 304, 305, 306) for name in SCHEDULES})


def schedule_scene(policy, case):
    if case == "trace-schedule-demo":
        return ("两次调度都返回 deadline。第一次余额和时刻不变；第二次余额减少 1，时刻推进 5。",
                "哪一次真正调用了工具？下一轮应从目录移除哪一项？")
    if any(h is None for h in (policy.schedule_evidence, policy.plan_evidence, policy.weigh_reports,
                               policy.reconcile_evidence, policy.retry_evidence, policy.reserve_evidence)):
        raise ValueError("需要 LAB-300、301 和 303 至 306")
    budget, deadline, mode, expected_tools, balance, end, reason = SCHEDULES[case]
    trace = []
    started = []
    observed = [TIMEOUT.finding]
    funds, clock = budget, 10
    rounds = 0
    pending = None

    def plan(label, facts, available, remaining):
        nonlocal pending
        if pending is not None:
            raise ValueError("上一份计划尚未结算")
        if (facts != tuple(observed) or remaining != funds or label != "symptom"
                or available != tuple(c for c in OPTIONS if c not in started)):
            raise ValueError("规划输入未同步实际消耗和可用目录")
        names = policy.plan_evidence("t7", label, facts, available, remaining)
        catalog = {c.name: c for c in available}
        if (type(names) is not tuple or len(names) > 2 or any(type(n) is not str or n not in catalog for n in names)
                or len(set(names)) != len(names)):
            raise ValueError("计划包含无效工具")
        selected = tuple(catalog[n] for n in names)
        if any(not c.allowed or not c.read_only or c.target.trace != "t7" for c in selected):
            raise ValueError("计划越权")
        trace.append(f"余额 {funds}，计划 {names or '停止'}")
        pending = selected
        return selected

    def step(selected, remaining, now):
        nonlocal rounds, pending
        if not pending or selected != pending:
            raise ValueError("步骤必须使用本轮完整的已校验计划")
        pending = None
        rounds += 1
        if rounds > len(OPTIONS) or (remaining, now) != (funds, clock):
            raise ValueError("重复调度或全局资源未同步")

        def run(tool, local, start, cutoff, width):
            if (not selected or tool != selected[0] or len(started) >= len(expected_tools)
                    or tool != expected_tools[len(started)]):
                raise ValueError("不应启动该检查")
            started.append(tool)

            def exchange(index, opened, closed):
                nonlocal funds, clock
                if opened < clock or closed != opened + 5 or closed > deadline or funds < tool.cost:
                    raise ValueError("调用超出全局限制")
                funds -= tool.cost
                clock = closed
                attempt = f"{tool.name}-{index}"
                reply = EvidenceReply(attempt, tool.name, opened + 1, 1, tool.target)
                batch = (reply,)
                if tool == MIRROR:
                    if mode == "silent" or (mode == "retry" and index == 1):
                        batch = ()
                    elif mode == "withdraw":
                        batch = (replace(reply, finding=None),)
                    elif mode == "conflict":
                        batch = (reply, replace(reply, finding=None))
                trace.append(f"{attempt} [{opened}, {closed})，扣费 {tool.cost}")
                return inspect_window(policy.reconcile_evidence, attempt, tool, opened, closed, batch)

            return policy.retry_evidence(tool, local, 2, start, cutoff, width, exchange)

        result = policy.reserve_evidence(selected, remaining, now, deadline, 5, run)
        if (result.remaining, result.next_start) != (funds, clock):
            raise ValueError("结算与实际执行不一致")
        if result.finding is not None:
            observed.append(result.finding)
        trace.append(f"首项 {result.status}，余额 {funds}，时刻 {clock}")
        return result

    result = policy.schedule_evidence(tuple(observed), OPTIONS, budget, 10,
                                      lambda facts: policy.weigh_reports("t7", facts), plan, step)
    verdict = ("supported", (3, 2)) if reason == "supported" else ("symptom", (1,))
    facts = (TIMEOUT.finding, *(c.target for c in expected_tools if c != MIRROR or mode == "retry"))
    expected = Schedule(reason, verdict, facts, tuple(c.name for c in expected_tools), balance, end)
    if (result != expected or tuple(started) != expected_tools or tuple(observed) != facts
            or (funds, clock) != (balance, end) or not rounds):
        raise ValueError("核对停止原因、实际工具和最终证据")
    answer = "同版回执冲突，暂停补查，请复核工具记录。" if reason == "review" else ANSWERS[verdict[0]]
    return (*trace, f"停止原因 {reason}，剩余 {balance}，时刻 {end}", answer)


def play(policy, case):
    if case.startswith("trace-schedule-"):
        return schedule_scene(policy, case)
    if case.startswith("trace-reserve-"):
        return reserve_scene(policy, case)
    if case.startswith("trace-retry-"):
        return retry_scene(policy, case)
    if case.startswith("trace-reply-"):
        return reply_scene(policy, case)
    if case.startswith("trace-run-"):
        return run_scene(policy, case)
    if case.startswith("trace-plan-"):
        return plan_scene(policy, case)
    if case == "trace-proof-demo":
        return ("用户问「数据库连不上，是策略拦截吗？禁止重启。」",
                "报告 B 和 D 分别记录丢包与规则命中，两份报告都由同一网关导出。",
                "若再拿到审计系统的规则记录，需要核对哪个请求编号才能使用？")
    if any(hook is None for hook in (policy.accept_read, policy.open_read, policy.verify_lines, policy.weigh_reports)):
        raise ValueError("需要 LAB-297 至 LAB-300")
    reports, expected = SCENES[case]
    sources = MappingProxyType({report.alias: report.ticket.key for report in reports})
    # 运行时固定整批候选及采集元数据，避免由模型挑掉反证。
    claims = tuple(Citation(report.alias, report.text) for report in reports)
    bodies = {r.ticket.key: f"请求 {r.finding.trace}\n{r.text}" for r in reports}
    with inbox() as path, closing(sqlite3.connect(path)) as db:
        with db:
            create_receiver(db)
            for report in reports:
                store_grant(db, report.ticket)
        for report in reports:
            outcome = receive_once(path, policy.accept_read, report.ticket, bodies[report.ticket.key], 12)
            if outcome != "accepted":
                raise ValueError("报告未按预期收录")
        if case == "trace-proof-revoked":
            with db:
                db.execute("DELETE FROM grants WHERE menu_id=? AND message_id=?", RULE.ticket.key)

        reads = []

        def open_page(key):
            reads.append(key)
            body = query_open(db, policy.open_read, SENT.recipient, key, 13)
            revoked = case == "trace-proof-revoked" and key == RULE.ticket.key
            if body != (None if revoked else bodies[key]):
                raise ValueError("原页或访问权限不一致")
            return body

        with db:
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            lines, positions = render_lines(policy, claims, sources, open_page)
        if tuple(reads) != tuple(sources.values()):
            raise ValueError("核验须覆盖本轮固定的来源并保持提议顺序")
        if expected is None:
            if positions is not None:
                raise ValueError("引用失效时不能继续归因")
            return lines
        if positions != (2,) * len(reports):
            raise ValueError("报告与可信采集记录未对齐")
    verdict = policy.weigh_reports("t7", tuple(report.finding for report in reports))
    if (verdict != expected or type(verdict) is not tuple or type(verdict[1]) is not tuple
            or any(type(index) is not int for index in verdict[1])):
        raise ValueError("请核对请求编号、独立来源、反证优先级和引用序号")
    label, indices = verdict
    return (ANSWERS[label], *(lines[i - 1] for i in indices), "本轮只读，未执行重启。")
