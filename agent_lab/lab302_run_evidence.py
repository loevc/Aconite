"""LAB-302 一次只执行一项检查，然后根据真实回执重新规划。

输入为请求编号、已核验记录、可信目录和初始预算。目录约束同 LAB-301。预算必须为
非负整数且排除 bool，否则在调用任何回调前抛 ValueError。不修改输入。

1. 每轮先调用一次 weigh(trace, 当前记录元组)，得到 LAB-300 的可信结论。
   supported、conflict、余额为零或候选用完时，直接返回 Investigation。
2. 否则调用一次 plan(trace, 标签, 当前记录元组, 剩余目录元组, 余额)。
   目录只移除已尝试项，其余保持原顺序。空元组表示结束。非空计划必须是
   1 至 2 个不同字符串组成的元组，均在剩余目录中，已授权、只读、请求编号匹配，
   target.kind 为 drop 或 rule，总成本不超过余额。整批预检失败抛 ValueError，
   不执行任何一项。规划器负责方案优劣，执行器无需重新求最优解。
3. 只调用 execute(计划第一项对应的 Check)，扣该项成本并记录名称。成功返回可信
   Finding，按原样追加。仅 execute 抛 TimeoutError 时也计费并移除此项，不新增证据。
   丢弃计划尾部，回到步骤 1。其余异常原样传播。最终结果保留最后的完整结论、
   全部实际记录、按执行顺序排列的尝试名称元组和余额。

提示：类比 Go 服务每轮重新调度。超时消耗的是调用额度，不能用预期结果填补证据。
复盘：若把旧计划全部发给线程池，首项返回反证时还能省下多少预算？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .report_verdict import AUDIT, MIRROR, OPTIONS, PROBE, TIMEOUT, Check, Finding, Investigation

HOOK = "run_evidence"


def solve(trace: str, findings: tuple[Finding, ...], options: tuple[Check, ...], budget: int,
          weigh: Callable, plan: Callable, execute: Callable[[Check], Finding]) -> Investigation:
    raise NotImplementedError("TODO LAB-302")


def check():
    initial = (TIMEOUT.finding,)
    symptom = ("symptom", (1,))
    forbidden = Mock(side_effect=AssertionError("不应触发此回调"))
    for bad in (-1, False, 2.5):
        try:
            solve("t7", initial, OPTIONS, bad, forbidden, forbidden, forbidden)
        except ValueError:
            continue
        raise AssertionError("无效预算")
    for verdict, options, budget in ((symptom, OPTIONS, 0), (symptom, (), 3),
                                     (("supported", (1, 2)), OPTIONS, 3), (("conflict", (2, 1)), OPTIONS, 3)):
        weigh = Mock(return_value=verdict)
        assert solve("t7", initial, options, budget, weigh, forbidden, forbidden) == Investigation(
            verdict, initial, (), budget)
        weigh.assert_called_once_with("t7", initial)

    pair = (MIRROR.name, PROBE.name)
    options = (MIRROR, PROBE, AUDIT)
    plan = Mock(side_effect=[pair, (AUDIT.name, PROBE.name), ()])
    execute = Mock(side_effect=[TimeoutError(), Finding("t7", "audit", "pass")])
    weigh = Mock(return_value=symptom)
    actual = (*initial, Finding("t7", "audit", "pass"))
    result = solve("t7", initial, options, 8, weigh, plan, execute)
    assert result == Investigation(symptom, actual, (MIRROR.name, AUDIT.name), 2)
    assert execute.call_args_list == [call(MIRROR), call(AUDIT)]
    assert plan.call_args_list == [call("t7", "symptom", initial, options, 8),
                                   call("t7", "symptom", initial, (PROBE, AUDIT), 7),
                                   call("t7", "symptom", actual, (PROBE,), 2)]
    assert weigh.call_args_list == [call("t7", initial), call("t7", initial), call("t7", actual)]

    # 最后一笔预算刚好用完，仍要让最后一份证据参与归因。
    confirmed = ("supported", (2, 1))
    weigh = Mock(side_effect=[("insufficient", ()), confirmed])
    plan = Mock(side_effect=[(PROBE.name,)])
    execute = Mock(side_effect=[PROBE.target])
    assert solve("t7", (MIRROR.target,), options, 2, weigh, plan, execute) == Investigation(
        confirmed, (MIRROR.target, PROBE.target), (PROBE.name,), 0)
    assert weigh.call_args_list[-1] == call("t7", (MIRROR.target, PROBE.target))
    execute.assert_called_once_with(PROBE)

    for invalid in (None, [], (1,), pair + (AUDIT.name,), (MIRROR.name, MIRROR.name),
                    (MIRROR.name, "unknown"), (MIRROR.name, "restart"), (MIRROR.name, "restricted"),
                    (MIRROR.name, "old-audit"), (MIRROR.name, AUDIT.name)):
        try:
            solve("t7", initial, OPTIONS, 3, Mock(return_value=symptom), Mock(return_value=invalid), forbidden)
        except ValueError:
            continue
        raise AssertionError("启动首项前应检查整份计划")
    error = TimeoutError("规划器超时")
    try:
        solve("t7", initial, OPTIONS, 3, Mock(return_value=symptom), Mock(side_effect=error), forbidden)
    except TimeoutError as exc:
        assert exc is error
    else:
        raise AssertionError("规划超时不属于工具执行超时")
