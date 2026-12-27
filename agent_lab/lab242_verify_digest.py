"""LAB-242 只凭模型可见的工具消息核验第二轮引用。

messages 是 241 输出的合法消息，编号唯一。draft 是不可信的 Citation 元组，顺序任意。
必须恰好覆盖每个消息编号一次，不能多、少或重复。state 必须一致。
对 ok，start 是非负 int（排除 bool），从零按 Python 字符串索引计数。quote 必须是
非空字符串，从 start 开始逐字匹配，不做大小写、空白或 Unicode 归一化。原文为空时
无法构造有效引用。对其他状态，start 和 quote 必须均为 None。字段类型错误也要拒绝。
任一错误返回 None，成功按消息顺序返回原 Citation 元组中的各项。输入只读。

提示：Java 的 UTF-16 下标与 Python 字符串下标不总是一致。用 emoji 验证边界。
复盘：如果运行时缓存里恰好有被省略的原文，能把模型的猜测算作有效引用吗？
"""

from .tool_receipts import STATUS_CITE, STATUS_ONLY, Citation, Message

HOOK = "verify_digest"


def solve(messages: tuple[Message, ...], draft: tuple[Citation, ...]) -> tuple[Citation, ...] | None:
    raise NotImplementedError("TODO LAB-242")


def check():
    hidden = Citation("r2", "omitted")
    assert solve(STATUS_ONLY, (STATUS_CITE, hidden)) == (hidden, STATUS_CITE)
    assert solve((), ()) == ()
    visible = (Message("a", "ok", "🙂 a🙂"),)
    valid = Citation("a", "ok", 1, " a")
    assert solve(visible, (valid,)) == (valid,)
    for start, quote in ((True, " a"), (1.0, " a"), (1, "a"), (2, "A"), (-1, "🙂"), (0, ""), (0, 3)):
        assert solve(visible, (Citation("a", "ok", start, quote),)) is None
    for draft in ((hidden,), (hidden, hidden), (hidden, STATUS_CITE, hidden),
                  (Citation("r2", "ok", 0, "日志"), STATUS_CITE), (Citation("r2", "timeout"), STATUS_CITE),
                  (Citation("r2", "omitted", 0), STATUS_CITE), (Citation("other", "omitted"), STATUS_CITE),
                  (Citation([], "omitted"), STATUS_CITE)):
        assert solve(STATUS_ONLY, draft) is None
    for state in ("conflict", "timeout"):
        cite = Citation("x", state)
        assert solve((Message("x", state),), (cite,)) == (cite,)
        assert solve((Message("x", state),), (Citation("x", state, None, "猜测"),)) is None
