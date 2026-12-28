"""LAB-293 另一条回复先提交，之前算出的追问还能发吗？

retries 是首次尝试之外的重试次数。非整数、bool 或负数在调用任何回调前抛 ValueError。
每次尝试调用一次 load()，将快照交给 decide 一次。它已绑定本条回复，返回
(新 MenuState, 动作)。ignore 直接返回，不写日志。其他动作只是一份提议。

调用 append(快照里的消息条数, 新状态的 status)。只有 appended 才能返回本轮动作。
replay 或 closed 返回 ignore，conflict 返回 conflict。只有 stale 可以重试，
有额度则丢弃旧提议，重新读和决策，否则返回 busy。未知写入结果抛 ValueError。
回调异常原样传播。不要在这里读取报告或发送消息。

提示：类比 Go 服务里的乐观锁重试，区分用户的作答次数和服务端的重试次数。
复盘：如果 SQL 只更新版本号再重放旧提议，最后一次机会用完后还会发出什么？
"""

from collections.abc import Callable
from unittest.mock import Mock, call

from .page_inbox import MenuReply, MenuState, PICK_TWO, VAGUE

HOOK = "retry_menu"


def solve(retries: int, load: Callable[[], MenuState],
          decide: Callable[[MenuState], tuple[MenuState, int | str]],
          append: Callable[[int, str], str]) -> int | str:
    raise NotImplementedError("TODO LAB-293")


def check():
    initial = MenuState(2)
    other = MenuReply("m4", "c", "哪一项")
    later = MenuState(1, (other,))
    ask = MenuState(1, (VAGUE,)), "ask"
    stop = MenuState(0, (other, VAGUE), "exhausted"), "stop"
    load = Mock(side_effect=[initial, later])
    decide = Mock(side_effect=[ask, stop])
    append = Mock(side_effect=["stale", "appended"])
    assert solve(1, load, decide, append) == "stop"
    assert load.call_args_list == [call(), call()]
    assert decide.call_args_list == [call(initial), call(later)]
    assert append.call_args_list == [call(0, "open"), call(1, "exhausted")]

    selected = MenuState(1, (PICK_TWO,), "selected")
    pick = selected, 2
    append = Mock(side_effect=["stale"])
    assert solve(2, Mock(side_effect=[initial, selected]),
                 Mock(side_effect=[pick, (selected, "ignore")]), append) == "ignore"
    append.assert_called_once_with(0, "selected")
    for result, expected in (("appended", 2), ("replay", "ignore"), ("closed", "ignore"),
                             ("conflict", "conflict"), ("stale", "busy")):
        write = Mock(side_effect=[result])
        assert solve(0, Mock(side_effect=[initial]), Mock(side_effect=[pick]), write) == expected
        write.assert_called_once_with(0, "selected")
    for budget in (0, 1, 3):
        write = Mock(return_value="stale")
        assert solve(budget, Mock(return_value=initial), Mock(return_value=pick), write) == "busy"
        assert write.call_count == budget + 1

    unused = Mock(side_effect=AssertionError("不得执行回调"))
    for bad in (-1, True, 1.5, "1"):
        try:
            solve(bad, unused, unused, unused)
        except ValueError:
            continue
        raise AssertionError("重试次数无效")
    try:
        solve(1, Mock(return_value=initial), Mock(return_value=ask), Mock(return_value="ok"))
    except ValueError:
        pass
    else:
        raise AssertionError("未知结果不能视为成功")
    error = OSError("提交结果未知")
    try:
        solve(1, Mock(side_effect=[initial]), Mock(side_effect=[pick]), Mock(side_effect=error))
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("异常必须传播")
