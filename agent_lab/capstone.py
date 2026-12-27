"""第 200 题综合演练。模型草稿和工具读数均为离线样本。"""

from dataclasses import dataclass, replace

from .partial_logs import ORIGINAL
from .runtime import Policies
from .session_rollout import Binding, Dispatch, NEW, PENDING, Release, TIMEOUT, resolve_order


@dataclass(frozen=True)
class Evidence:
    ticket: str
    turn: int
    call: str
    tool: str
    percent: int


TICKET = "DB-7"
TURN = 3
QUESTION = "DB-7 的磁盘用量是多少？请注明读数来源。"
READING = Evidence(TICKET, TURN, "req-2", "direct", 42)
PRIOR = replace(READING, turn=2, percent=100)
DRAFT = {"call": "req-2", "tool": "direct", "percent": 42}
DRAFTS = {
    "disk-grounded": ((PRIOR, READING), DRAFT),
    "disk-stale": ((PRIOR, READING), dict(DRAFT, percent=100)),
    "disk-mixed": ((READING,), dict(DRAFT, tool="mirror")),
    "disk-ambiguous": ((READING, replace(READING, percent=41)), DRAFT),
}
CASES = {case: (199,) for case in DRAFTS}
CASES["disk-draft-demo"] = ()


@dataclass(frozen=True)
class Scenario:
    history: tuple[Dispatch, ...]
    budget: int
    available: str | None
    stale: bool = False
    series: str | None = None


RETRY = Scenario((TIMEOUT,), 1, "direct")
ROLLBACK = replace(RETRY, series="rollout-harm")
RUNS = {
    "disk-resume": RETRY,
    "disk-wait": Scenario((PENDING,), 0, None),
    "disk-budget": Scenario((), 1, "mirror"),
    "disk-exhaust": Scenario((), 2, None),
    "disk-last": Scenario((), 2, "mirror"),
    "disk-reject": replace(RETRY, stale=True),
    "disk-rollback": ROLLBACK,
    "disk-expand": Scenario((), 1, "mirror", series="rollout-expand"),
}
CASES.update({name: tuple(range(193 if spec.series else 198, 201)) for name, spec in RUNS.items()})
CASES["disk-agent-demo"] = ()
STOP_TEXT = {
    "wait": "已有请求在途，等待回执。",
    "budget": "本轮调用额度已用完，无法确认磁盘用量。",
    "exhausted": "所有工具均已超时，无法确认磁盘用量。",
}


def run_agent(policy, spec):
    if policy.disk_agent is None:
        raise ValueError("需要 LAB-200")
    if policy.resume_call is None:
        raise ValueError("需要 LAB-198")
    order, summary = ORIGINAL, "fixed old"
    if spec.series:
        saved, bucket = (NEW, 10) if spec.history else (None, 30)
        order, summary = resolve_order(policy, spec.series, saved, bucket)
    history = list(spec.history)
    trace = [QUESTION, summary, f"restored={history} budget={spec.budget}"]
    evidence = [PRIOR]
    remaining = spec.budget
    expected = None
    final = None

    def decide():
        nonlocal expected
        if expected is not None:
            raise ValueError("上一步决策尚未处理")
        expected = policy.resume_call(order, tuple(history))
        trace.append(f"next={expected}")
        return expected

    def invoke(tool):
        nonlocal remaining, expected
        if tool != expected or tool not in order or remaining <= 0:
            raise ValueError("未获调度或调用额度不足")
        if any(d.tool == tool or d.status != "timeout" for d in history):
            raise ValueError("重复调用或已有未结束的请求")
        remaining -= 1
        expected = None
        status = "ok" if tool == spec.available else "timeout"
        history.append(Dispatch(tool, status))
        call = f"req-{len(history)}"
        trace.append(f"{call} {tool} {status} remaining={remaining}")
        if status == "ok":
            evidence.append(replace(READING, call=call, tool=tool))

    def answer():
        nonlocal final
        if expected != "finish" or final is not None or len(evidence) != 2:
            raise ValueError("缺少本轮成功读数或重复生成回答")
        current = evidence[-1]
        draft = dict(DRAFT, call=current.call, tool=current.tool,
                     percent=PRIOR.percent if spec.stale else current.percent)
        selected = verify(policy, tuple(evidence), draft)
        trace.append("draft=verified" if selected else "draft=rejected")
        final = render(selected)
        return final

    result = policy.disk_agent(spec.budget, decide, invoke, answer)
    if expected == "finish":
        if final is None or result != final:
            raise ValueError("请原样返回核验后的回答")
    elif expected in ("wait", "exhausted") and result == expected:
        final = STOP_TEXT[result]
    elif expected in order and not remaining and result == "budget":
        final = STOP_TEXT[result]
    else:
        raise ValueError("停止原因与最后一次调度不符")
    return (*trace, final)


def verify(policy, evidence, draft):
    if policy.verify_disk is None:
        raise ValueError("需要 LAB-199")
    selected = policy.verify_disk(TICKET, TURN, evidence, draft.copy())
    if selected is not None and selected not in evidence:
        raise ValueError("引用必须来自实际读数")
    return selected


def render(selected):
    if selected is None:
        return "草稿未通过核验，本轮无法确认磁盘用量。"
    return (f"{selected.ticket} 本轮观测到的磁盘用量为 {selected.percent}%。"
            f"来源 {selected.tool}，调用 {selected.call}。")


def demo():
    """固定回放一条录制路径，复用正式的调用、扣费与渲染过程。"""
    actions = iter(("direct", "finish"))

    def recording(budget, decide, invoke, answer):
        invoke(decide())
        decide()
        return answer()

    scripted = Policies(rollout_gate=lambda batches: "rollback",
                        apply_advice=lambda state, message: Release(8, 0, 8),
                        bind_session=lambda *args: Binding("s1", "old", 8),
                        resume_call=lambda *args: next(actions),
                        verify_disk=lambda *args: READING,
                        disk_agent=recording)
    return ("预录示例 · 不计入验收", *run_agent(scripted, ROLLBACK))


def play(policy: Policies, case: str) -> tuple[str, ...]:
    if case == "disk-agent-demo":
        return demo()
    if case in RUNS:
        return run_agent(policy, RUNS[case])
    if case == "disk-draft-demo":
        return (QUESTION, f"turn={TURN}", str(PRIOR), str(READING), f"draft={DRAFTS['disk-stale'][1]}")
    return (render(verify(policy, *DRAFTS[case])),)
