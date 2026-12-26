"""LAB-80 · 备用模型已接管时，原请求的迟到响应不能再触发动作。

batch 是决定执行前收齐的一批响应，按送达顺序排列。active 是当前有效请求 ID。
忽略其他 ID，即使它们来自同一模型。没有匹配项返回 None。匹配项的 reply
按 LLMResponse 完整值比较，全部一致则返回首次匹配在原批次中的下标（从 0 开始），
否则抛 ValueError。必须检查整个批次。不要解析内容或判断截断，交给 LAB-42 和 01。
提示　类比 Go 消费者的一批消息，区分业务请求 ID 和消息所在位置。
复盘　若同一回调在下个批次再次到达，单批去重为什么不能保证工具只执行一次？
"""

from src.aconite.llm.response import DoneReason, LLMResponse

from .routing import Delivery

HOOK = "winner"


def solve(batch: tuple[Delivery, ...], active: str) -> int | None:
    raise NotImplementedError("TODO LAB-80")


def check():
    reply = LLMResponse("m", "a", done_reason=DoneReason.STOP)
    old = Delivery("old", reply)
    current = Delivery("new", reply)
    copy = Delivery("new", LLMResponse("m", "a", done_reason=DoneReason.STOP))
    unrelated = Delivery("old", LLMResponse("m", "b"))
    assert solve((), "new") is None
    assert solve((old, unrelated), "new") is None
    index = solve((old, current, unrelated, copy), "new")
    assert type(index) is int and index == 1, "原始下标与值相等"
    cut = Delivery("new", LLMResponse("m", "a", done_reason=DoneReason.LENGTH))
    assert solve((cut, old), "new") == 0, "截断交给下一层"
    for other in (cut, Delivery("new", LLMResponse("m", "b", done_reason=DoneReason.STOP))):
        try:
            solve((current, old, copy, other), "new")
        except ValueError:
            continue
        raise AssertionError("后到的冲突响应不能被忽略")
