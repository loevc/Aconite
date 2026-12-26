"""LAB-48 · 把并发结果交给下一轮模型，不让超时冒充事实。

输入为一次经过超时控制的 Outcome。返回 Result，key、tool 取自本次 call。
text 是 JSON 字符串。成功时对象恰有 ok 和 value 两个字段，分别为布尔真和
工具原始文本，即使原文为空或看起来像另一个 JSON 对象也要保留字符串类型。
超时时对象恰有 ok 和 error 两个字段，值分别为布尔假和字符串 timeout。
非空 result 的 key 或 tool 与 call 不符时抛 ValueError。不能靠字符串内容推断状态。
提示　对照 Go 中零值与 error 的区分。考虑为什么不能直接拼接 JSON 字符串。
复盘　如果让模型基于部分结果给出报告，哪些结论必须等到补查成功？
"""

import json

from .dialogue import Call, Result
from .parallel import Outcome

HOOK = "envelope"


def solve(outcome: Outcome) -> Result:
    raise NotImplementedError("TODO LAB-48")


def check():
    call = Call("r7", "logs")
    timeout = solve(Outcome(call, None))
    assert (timeout.key, timeout.tool) == ("r7", "logs"), "超时也要保留调用标识"
    data = json.loads(timeout.text)
    assert data == {"ok": False, "error": "timeout"} and data["ok"] is False, "明确失败"
    for text in ("", "timeout", '换行\n{"ok":false}', "  "):
        result = solve(Outcome(call, Result("r7", "logs", text)))
        assert (result.key, result.tool) == ("r7", "logs"), "成功保留来源"
        data = json.loads(result.text)
        assert data == {"ok": True, "value": text} and data["ok"] is True, "保留原文"
    for wrong in (Result("r8", "logs", ""), Result("r7", "disk", "")):
        try:
            solve(Outcome(call, wrong))
        except ValueError:
            continue
        raise AssertionError("拒绝错配结果")
