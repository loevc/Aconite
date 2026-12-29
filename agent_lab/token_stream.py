"""用同步迭代器记录模型拉取、交付、关闭与前缀释放的实际顺序。"""

from contextlib import contextmanager
from dataclasses import dataclass

from .prompt_cache import PROMPT, SCOPE, PrefixHit, PrefillBudget, PrefillPlan


@contextmanager
def scripted_stream(events, script):
    events.append("open")

    def pull():
        for item in script:
            events.append("pull")
            if isinstance(item, BaseException):
                raise item
            yield item
        events.append("eof")

    source = pull()
    try:
        yield source
    finally:
        source.close()
        events.append("close")


@dataclass(frozen=True)
class StreamObservation:
    request: str
    reason: str
    pulled: int
    acknowledged: int


@dataclass(frozen=True)
class GenerationReceipt:
    request: str
    generated: int


@dataclass(frozen=True)
class StreamUsage:
    charged: int
    held: int
    released: int


@dataclass(frozen=True)
class UsageRecord:
    request: str
    usage: StreamUsage
    final: bool


@dataclass(frozen=True)
class UsageUpdate:
    record: UsageRecord
    charge: int
    release: int


def delta_scene(policy, case):
    if case == "trace-ledger-delta-demo":
        return ("请求已计 30 点，另有 10 点冻结。最终回执显示总共应计 35 点、释放 5 点。",
                "同一回执连续到达两次。每次分别应从冻结额划走多少？")
    if policy.reconcile_usage is None:
        raise ValueError("需要 LAB-356")
    request = "gen-7"
    pending, settled = StreamUsage(30, 10, 0), StreamUsage(35, 0, 5)
    if case == "trace-ledger-delta-flow":
        if policy.meter_stream is None:
            raise ValueError("需要 LAB-355")
        plan = PrefillPlan("admit", 4, 4, 40)
        obs = StreamObservation(request, "error", 2, 1)
        pending = policy.meter_stream(plan, obs, None)
        settled = policy.meter_stream(plan, obs, GenerationReceipt(request, 3))
        if (pending, settled) != (StreamUsage(30, 10, 0), StreamUsage(35, 0, 5)):
            raise ValueError("先核对断线时的预估和最终生成量")
    estimate = UsageRecord(request, pending, False)
    final = UsageRecord(request, settled, True)
    current = UsageRecord(request, StreamUsage(0, 40, 0), False)
    for incoming, expected in ((estimate, UsageUpdate(estimate, 30, 0)),
                               (final, UsageUpdate(final, 5, 5)),
                               (final, UsageUpdate(final, 0, 0)),
                               (estimate, UsageUpdate(final, 0, 0))):
        update = policy.reconcile_usage(current, incoming)
        if update != expected:
            raise ValueError("核对增量与最终状态，重复回执和迟到预估都不能重复划账")
        current = update.record
    if case == "trace-ledger-delta-conflict":
        try:
            policy.reconcile_usage(current, UsageRecord(request, StreamUsage(40, 0, 0), True))
        except ValueError:
            return ("同一请求的两份最终回执相互矛盾，保留原记录并报告冲突。",)
        raise ValueError("冲突回执不能当作重复消息跳过")
    return ("首次计入 30 点，最终补计 5 点并释放 5 点。", "重复回执和迟到预估均未改变账目。")


def meter_scene(policy, case):
    if case == "trace-meter-demo":
        return ("输入已花 20 点，输出最多 4 个 token，每个 5 点。共预留 40 点。",
                "客户端拉取两个，第二个交付时断线。读者只确认一个，模型可能已生成更多。",
                "回执到达前能释放多少点？若最终生成三个呢？")
    if policy.meter_stream is None:
        raise ValueError("需要 LAB-355")
    plan = PrefillPlan("admit", 4, 4, 40)
    request = "gen-7"
    observation = StreamObservation(request, "error", 2, 1)
    if case == "trace-meter-flow":
        if policy.drain_tokens is None:
            raise ValueError("需要 LAB-354")
        events, received = [], []
        failure = BrokenPipeError("交付失败")

        def emit(token):
            if received:
                raise failure
            received.append(token)
            return True

        try:
            policy.drain_tokens(scripted_stream(events, ("磁", "盘", "满")), plan.output, emit)
        except BrokenPipeError as exc:
            if exc is not failure:
                raise
        else:
            raise ValueError("交付断线必须上抛")
        if events != ["open", "pull", "pull", "close"] or received != ["磁"]:
            raise ValueError("断线后停止拉取并关闭流")
        observation = StreamObservation(request, "error", events.count("pull"), len(received))
    if case == "trace-meter-cancel":
        observation = StreamObservation(request, "cancel", 2, 2)
    lines = []
    for receipt, expected in ((None, StreamUsage(30, 10, 0)),
                              (GenerationReceipt(request, 3), StreamUsage(35, 0, 5))):
        usage = policy.meter_stream(plan, observation, receipt)
        if usage != expected:
            raise ValueError("区分读者确认量、已拉取量和模型最终生成量")
        phase = "等待回执" if receipt is None else "最终回执"
        lines.append(f"{phase}，已计 {usage.charged} 点，冻结 {usage.held} 点，释放 {usage.released} 点。")
    if case == "trace-meter-late":
        try:
            policy.meter_stream(plan, observation, GenerationReceipt("gen-6", 2))
        except ValueError:
            lines.append("上一请求的迟到回执被拒绝。")
        else:
            raise ValueError("不能用其他请求的回执结算")
    return tuple(lines)


def drain_scene(policy, case):
    if case == "trace-drain-demo":
        return ("模型依次准备输出「磁」「盘」「满」。读者收到「盘」后停止。",
                "请预测拉取次数。输出流和缓存谁应先释放？")
    if policy.drain_tokens is None:
        raise ValueError("需要 LAB-354")
    events = []
    failure = TimeoutError("第三次拉取超时")
    script = ("磁", "盘", failure if case == "trace-drain-error" else "满")
    limit = 2 if case == "trace-drain-limit" else 3
    expected = ["open", "pull", "磁", "pull", "盘"]

    def emit(token):
        events.append(token)
        return not (case == "trace-drain-stop" and token == "盘")

    def consume(bound):
        return policy.drain_tokens(scripted_stream(events, script), bound, emit)

    if case == "trace-drain-flow":
        if policy.launch_prefill is None:
            raise ValueError("需要 LAB-353")
        hint = PrefixHit("tools", 8)
        plan = PrefillPlan("admit", 4, 3, 35)

        @contextmanager
        def pin(scope, tokens, estimate):
            events.append("pin")
            try:
                yield hint
            finally:
                events.append("release")

        def generate(tokens, hit, current):
            if (tokens, hit, current) != (PROMPT, hint, plan):
                raise ValueError("生成参数与锁定的前缀不符")
            return consume(current.output)

        result = policy.launch_prefill(SCOPE, PROMPT, hint, PrefillBudget(16, 3, 6, 38),
                                       pin, lambda *_: plan, generate)
        if result != ("admit", "limit") or events != ["pin", *expected, "pull", "满", "close", "release"]:
            raise ValueError("消费期间保持缓存有效，先关闭流再释放缓存")
        return (" → ".join(events),)

    try:
        reason = consume(limit)
    except TimeoutError as exc:
        if exc is failure and events == [*expected, "pull", "close"]:
            return ("第三次拉取超时，已关闭流并向上层传递原异常。",)
        raise
    wanted = "cancel" if case == "trace-drain-stop" else "limit"
    if case == "trace-drain-error" or events != [*expected, "close"] or reason != wanted:
        raise ValueError("检查交付顺序、停止原因和多余拉取")
    return (" → ".join(events), f"停止原因 {reason}")
