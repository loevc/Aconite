"""LAB-146 · 开始执行前验证整批提议。

proposals 非空且调用 ID 已验证。raw 必须是一个 JSON 对象，恰有 tool
和 host 两个字符串字段，不允许重复键。host 必须精确匹配本轮授权主机，
工具名必须在 costs 中。单价为正整数，budget 为非负整数。同名工具可以
多次调用，逐次收费。整批总价不得超过预算。任一条件不符抛 ValueError。
全部通过才按提议顺序返回 Call 元组，不改变 costs，不执行任何工具。
提示　类比 Java 的请求校验，考虑 JSON 转成普通字典时会丢掉什么信息。
复盘　若边校验边执行，最后一项越权时前面的调用是否已经消耗了预算？
"""

from .dialogue import Call
from .multiplex import Proposal

HOOK = "preflight_calls"


def solve(proposals: tuple[Proposal, ...], host: str, costs: dict[str, int], budget: int) -> tuple[Call, ...]:
    raise NotImplementedError("TODO LAB-146")


def check():
    costs = {"read": 2}
    raw = '{"host":"x", "tool":"read"}'
    first = Proposal("z", raw)
    pair = (first, Proposal("a", raw))
    assert solve(pair, "x", costs, 4) == (Call("z", "read"), Call("a", "read"))
    assert costs == {"read": 2}
    for text, budget in ((raw, 3), ("[]", 4), ("{", 4), (raw + raw, 4),
                         ('{"host":"y","tool":"read"}', 4), ('{"host":"x","tool":"write"}', 4),
                         ('{"host":"x","tool":[]}', 4), ('{"host":1,"tool":"read"}', 4),
                         ('{"tool":"read"}', 4), ('{"host":"x","tool":"read","args":{}}', 4),
                         ('{"host":"x","tool":"write","tool":"read"}', 4),
                         ('{"host":"x","host":"x","tool":"read"}', 4)):
        try:
            solve((first, Proposal("b", text)), "x", costs, budget)
        except ValueError:
            continue
        raise AssertionError(f"整批应被拒绝 {text=} {budget=}")
