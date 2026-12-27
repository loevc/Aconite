"""LAB-241 固定字节窗口里如何保留所有工具回执？

outcomes 是 240 的合法结果。每个结果对应一条 Message，顺序和编号不变。timeout 和
conflict 原样保留。先将所有 ok 记为 omitted 且无正文，再按原顺序尝试恢复整条 ok。
若恢复后整批超出 limit 就跳过这一条，继续尝试后面的。禁止截断或改写正文。
计费以 len(wire(messages)) 为准，包含 JSON 转义、字段名和数组边界。limit 为非负
整数。初始占位版也放不下时抛 ValueError。输入只读，批次最多四项。

提示：如同 Go 中计算 JSON 请求的 Content-Length，汉字和转义符会影响最终字节数。
复盘：为什么空正文有时比 omitted 占位更省字节？本题仍优先要求占位版能装下。
"""

from .tool_receipts import FAST, MINIMAL, SLOW, STATUS_ONLY, Message, Outcome, wire

HOOK = "pack_receipts"


def solve(outcomes: tuple[Outcome, ...], limit: int) -> tuple[Message, ...]:
    raise NotImplementedError("TODO LAB-241")


def check():
    pair = (Outcome("r2", "ok", SLOW.text), Outcome("r1", "ok", FAST.text))
    assert solve(pair, len(wire(MINIMAL))) == MINIMAL
    assert solve(pair, len(wire(STATUS_ONLY))) == STATUS_ONLY
    first = (Message("r2", "ok", SLOW.text), MINIMAL[1])
    assert solve(pair, len(wire(first))) == first
    assert solve(pair, 512) == (first[0], STATUS_ONLY[1])
    assert solve((Outcome("x", "timeout"), Outcome("y", "conflict")), 512) == (
        Message("x", "timeout"), Message("y", "conflict"))
    quoted = '模型说 "停止"\n' * 2
    full = (Message("x", "ok", quoted),)
    assert solve((Outcome("x", "ok", quoted),), len(wire(full)) - 1) == (Message("x", "omitted"),)
    assert solve((Outcome("x", "ok", ""),), 512) == (Message("x", "ok", ""),)
    assert solve((), 2) == ()
    try:
        solve(pair, len(wire(MINIMAL)) - 1)
    except ValueError:
        return
    raise AssertionError("窗口不足时不能丢弃某次调用")
