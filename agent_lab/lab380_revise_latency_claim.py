"""LAB-380 模型每次修好一个问题，却把旧错误带了回来，何时停止？

初稿 initial 已完成结构解析。audit(draft) 是绑定同一份证据的纯函数，
返回 LAB-379 问题代码元组。revise(draft, issues) 模拟一次模型修订。
limit 为非负整数，排除 bool，非法时在调用前抛 ValueError。

即使 limit 为零也要审查初稿。每份新稿只审一次。无问题立即返回
ReviewResult("approved", 当前稿, 已调用修订次数, ())。仍有问题且已用尽
次数时返回 "exhausted"。否则传入当前稿及完整问题元组修订，次数加一。
仅 revise 抛 TimeoutError 时返回 "timeout"，这次也计数。其余异常上抛。

若返回的稿件与任意已审草稿内容完全相同，直接返回 "cycle"，沿用那份稿的
问题代码，不再审查。循环优先于次数耗尽。逐字段比较，数值类型也须相同
（例如 True、1、1.0 不同），evidence 顺序参与比较。相同问题代码可以
对应不同稿件。所有未通过结果 approved=None，issues 取停止时对应稿的问题。

提示：类比 Java 重试器，区分首次检查与付费调用。不要重新执行诊断工具。
复盘：为什么只缓存上一次问题列表无法识别 A → B → A？
"""

from collections.abc import Callable
from dataclasses import replace
from unittest.mock import Mock, call

from .latency_metrics import LatencyClaim
from .latency_report import ReviewResult

HOOK = "revise_latency_claim"


def solve(initial: LatencyClaim, limit: int, audit: Callable, revise: Callable) -> ReviewResult:
    raise NotImplementedError("TODO LAB-380")


def check():
    a = LatencyClaim(9500, 1, 1, "met", 1, 1, 0, (("s", "exact"),))
    b = replace(a, spent=2)
    good = replace(a, spent=1)
    issues = ("spent",)
    unused = Mock(side_effect=AssertionError("不应调用"))
    assert solve(good, 0, Mock(return_value=()), unused) == ReviewResult("approved", good, 0, ())
    assert solve(a, 0, Mock(return_value=issues), unused) == ReviewResult("exhausted", None, 0, issues)
    for last, expected in ((a, ReviewResult("cycle", None, 2, issues)),
                           (good, ReviewResult("approved", good, 2, ()))):
        audit = Mock(side_effect=[issues, issues, ()])
        revise = Mock(side_effect=[b, last])
        assert solve(a, 2, audit, revise) == expected
        assert audit.call_count == (2 if last == a else 3)
        assert revise.call_args_list == [call(a, issues), call(b, issues)]
    for bad in (True, 1.0):
        audit = Mock(side_effect=[issues, ()])
        assert solve(replace(good, spent=bad), 1, audit, Mock(return_value=good)) == ReviewResult(
            "approved", good, 1, ())
    errors = ("total", "spent")
    timeout = Mock(side_effect=TimeoutError())
    assert solve(a, 1, Mock(return_value=errors), timeout) == ReviewResult("timeout", None, 1, errors)
    timeout.assert_called_once_with(a, errors)
    for bad in (-1, True, 1.0):
        try:
            solve(a, bad, unused, unused)
        except ValueError:
            continue
        raise AssertionError("先检查修订上限")
    error = TimeoutError()
    try:
        solve(a, 2, Mock(side_effect=error), unused)
    except TimeoutError as exc:
        assert exc is error
    else:
        raise AssertionError("审查超时应上抛")
