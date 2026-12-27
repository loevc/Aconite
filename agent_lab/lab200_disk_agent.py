"""LAB-200 综合题 · 完成一次可恢复的磁盘问答。

budget 是本次恢复后还可新增的调用次数，非负。每次先调用 decide()，包括零额度时。
wait 或 exhausted 直接返回同名字符串。finish 时恰好调用一次 answer() 并原样返回，
即使草稿未通过。direct 或 mirror 表示请求发起工具调用，没额度返回 budget 字符串。
有额度时调用 invoke(工具名)，每次消耗一个名额，无论成功或超时。之后重新决策。
未知动作抛 ValueError。回调异常原样传播。不能从 invoke 的返回值推测下一步。

提示：类比 Go 的事件循环。发起工具、读取状态和生成答案是三种不同的操作。
复盘：为什么最后一次调用用光预算后还需要再做一次决策？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

HOOK = "disk_agent"


def solve(budget: int, decide: Callable[[], str], invoke: Callable[[str], None],
          answer: Callable[[], str]) -> str:
    raise NotImplementedError("TODO LAB-200")


def check():
    unused = Mock(side_effect=AssertionError)
    for action in ("wait", "exhausted"):
        assert solve(0, Mock(side_effect=[action]), unused, unused) == action
    assert solve(0, Mock(side_effect=["finish"]), unused, lambda: "已核验") == "已核验"
    assert solve(0, Mock(side_effect=["direct"]), unused, unused) == "budget"
    flow = Mock()
    flow.decide.side_effect = ["mirror", "direct", "finish"]
    flow.answer.return_value = "草稿未通过"
    assert solve(2, flow.decide, flow.invoke, flow.answer) == "草稿未通过"
    assert flow.mock_calls == [call.decide(), call.invoke("mirror"), call.decide(),
                               call.invoke("direct"), call.decide(), call.answer()]
    invoke = Mock()
    assert solve(1, Mock(side_effect=["direct", "mirror"]), invoke, unused) == "budget"
    invoke.assert_called_once_with("direct")
    try:
        solve(2, Mock(side_effect=["restart"]), unused, unused)
    except ValueError:
        return
    raise AssertionError("未知动作必须拒绝")
