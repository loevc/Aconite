"""LAB-354 用户停止阅读后，模型流还会多生成一个 token 吗？

stream 是一次性同步上下文管理器，进入后得到迭代器。每次成功拉取返回一个
已解码 token 字符串，空串也计一个。limit 是 LAB-352 的输出上限，必须为
正整数，排除 bool，非法时抛 ValueError，不进入流。输入回调可信。

进入流一次，每拉取一个 token 立即调用 emit(token)，不预读、不攒批。
emit 返回 False 表示该 token 已收到，但读者不再继续，返回 "cancel"。
若读者继续但已交付 limit 个，返回 "limit"，不要再探测流是否耗尽。
若在达到上限之前迭代器自然结束，返回 "end"。取消与上限同时发生时取消优先。

所有离开路径都必须退出已进入的流，由管理器负责关闭底层连接。拉取和交付
异常原样上抛，不重试。管理器不会吞异常。LAB-353 在外层持有缓存，本题
只负责流的生命周期。框架用停止原因字符串作为同步回调结果，文本交给 emit。

提示：类比 Go 的流式读取，每次读取都可能引发下一次计算。复盘：如果读者
在第二次交付时抛异常，已生成数量和确认收到的数量一定相等吗？
"""

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager
from unittest.mock import Mock

from .token_stream import scripted_stream

HOOK = "drain_tokens"


def solve(stream: AbstractContextManager[Iterator[str]], limit: int,
          emit: Callable[[str], bool]) -> str:
    raise NotImplementedError("TODO LAB-354")


def check():
    for bad in (0, -1, True, 1.0):
        events = []
        emit = Mock()
        try:
            solve(scripted_stream(events, ("x",)), bad, emit)
        except ValueError:
            assert not events and not emit.called
        else:
            raise AssertionError("打开流前先验证输出上限")

    def exercise(script, bound, responses, reason, trace):
        events = []
        answers = iter(responses)

        def emit(token):
            events.append(token)
            response = next(answers)
            if isinstance(response, BaseException):
                raise response
            return response

        try:
            actual = solve(scripted_stream(events, script), bound, emit)
        except (TimeoutError, BrokenPipeError) as exc:
            assert exc is reason
        else:
            assert actual == reason
        assert events == ["open", *trace, "close"], events

    unexpected = AssertionError("不应预读")
    exercise((), 1, (), "end", ["eof"])
    exercise(("", "甲"), 3, (True, True), "end", ["pull", "", "pull", "甲", "eof"])
    exercise(("甲",), 1, (True,), "limit", ["pull", "甲"])
    exercise(("甲", unexpected), 1, (False,), "cancel", ["pull", "甲"])
    exercise(("甲", unexpected), 3, (False,), "cancel", ["pull", "甲"])
    exercise(("甲", "乙", unexpected), 2, (True, True), "limit", ["pull", "甲", "pull", "乙"])
    timeout, broken = TimeoutError(), BrokenPipeError()
    exercise(("甲", timeout), 3, (True,), timeout, ["pull", "甲", "pull"])
    exercise(("甲", unexpected), 2, (broken,), broken, ["pull", "甲"])
