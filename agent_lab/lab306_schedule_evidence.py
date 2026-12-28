"""LAB-306 把逐项执行、重试与预留接成通用调度循环。

输入合法，工具名称唯一。回调可信且已绑定请求编号和总截止时刻。返回 Schedule，
保留停止原因、最后一次完整归因、全部实际证据、按启动顺序排列的工具名称元组、
全局余额和当前时刻。每个工具可在步骤内部重试，但在 attempted 中只记一次。

1. 每轮先调用一次 weigh(当前证据元组)。依次检查以下出口：标签 supported 或
   conflict 以标签本身停止，零余额返回 budget，目录为空返回 no-tools。
2. 调用一次 plan(标签, 当前证据元组, 剩余目录元组, 余额)，返回已校验的 Check
   元组。空计划返回 no-plan。否则调用一次 step(完整计划, 余额, 当前时刻)。
3. step 返回 LAB-305 的 StepResult。若余额与时刻均未改变，整份计划未启动，
   立即以返回的 budget 或 deadline 停止，不记尝试。否则采用返回的余额与时刻，
   只记录并移除首项，保留其他工具的目录顺序。永远丢弃旧计划，不能直接执行尾项。
4. 已启动时，回执 conflict 立即以 review 停止，沿用本轮归因。ok 追加实际 finding。
   其余情况（withdrawn、exhausted、局部 budget 或 deadline）不追加证据。
   除 review 外都回到步骤 1，即使最后一次调用刚好耗尽预算。异常原样传播。

提示：类比 Java 调度器，区分局部资源限制与全局终止条件。每次继续前目录都应缩小。
复盘：为什么工具回执冲突和两份合法证据的结论冲突需要不同的停止原因？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .report_verdict import AUDIT, GATEWAY, MIRROR, PROBE, TIMEOUT, Check, Finding, Schedule, StepResult

HOOK = "schedule_evidence"


def solve(findings: tuple[Finding, ...], options: tuple[Check, ...], budget: int, start: int,
          weigh: Callable, plan: Callable, step: Callable[..., StepResult]) -> Schedule:
    raise NotImplementedError("TODO LAB-306")


def check():
    initial = (TIMEOUT.finding,)
    verdict = ("symptom", (1,))
    pair = (MIRROR, PROBE)
    forbidden = Mock(side_effect=AssertionError("已停止，禁止继续回调"))
    for funds, options, reason in ((0, pair, "budget"), (4, (), "no-tools")):
        assert solve(initial, options, funds, 9, Mock(return_value=verdict), forbidden, forbidden) == Schedule(
            reason, verdict, initial, (), funds, 9)
    for status in ("budget", "deadline"):
        step = Mock(side_effect=[StepResult(status, None, 4, 9)])
        assert solve(initial, pair, 4, 9, Mock(side_effect=[verdict]), Mock(return_value=pair), step) == (
            Schedule(status, verdict, initial, (), 4, 9))
    for status in ("withdrawn", "budget", "deadline", "exhausted"):
        plan = Mock(side_effect=[pair, ()])
        step = Mock(side_effect=[StepResult(status, None, 3, 14)])
        assert solve(initial, pair, 4, 9, Mock(side_effect=[verdict, verdict]), plan, step) == Schedule(
            "no-plan", verdict, initial, (MIRROR.name,), 3, 14)
        assert plan.call_args_list[-1] == call("symptom", initial, (PROBE,), 3)
    clash = Mock(side_effect=[StepResult("conflict", None, 0, 14)])
    assert solve(initial, (MIRROR,), 1, 9, Mock(side_effect=[verdict]), Mock(return_value=(MIRROR,)), clash) == (
        Schedule("review", verdict, initial, (MIRROR.name,), 0, 14))
    conflict = ("conflict", (1, 2))
    opposed = (GATEWAY.target, Finding("t7", "probe", "pass"))
    assert solve(opposed, pair, 4, 9, Mock(return_value=conflict), forbidden, forbidden).reason == "conflict"

    options = (GATEWAY, MIRROR, PROBE, AUDIT)
    second = (AUDIT, GATEWAY)
    plan = Mock(side_effect=[pair, second, (GATEWAY,)])
    final = ("supported", (3, 2))
    weigh = Mock(side_effect=[verdict, verdict, verdict, final])
    step = Mock(side_effect=[StepResult("withdrawn", None, 6, 15), StepResult("ok", AUDIT.target, 1, 20),
                             StepResult("ok", GATEWAY.target, 0, 25)])
    facts = (*initial, AUDIT.target, GATEWAY.target)
    assert solve(initial, options, 7, 10, weigh, plan, step) == Schedule(
        "supported", final, facts, (MIRROR.name, AUDIT.name, GATEWAY.name), 0, 25)
    assert step.call_args_list == [call(pair, 7, 10), call(second, 6, 15), call((GATEWAY,), 1, 20)]
    assert plan.call_args_list[1] == call("symptom", initial, (GATEWAY, PROBE, AUDIT), 6)
    assert weigh.call_args_list == [call(initial), call(initial), call(facts[:2]), call(facts)]
