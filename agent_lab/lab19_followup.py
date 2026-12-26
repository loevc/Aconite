"""LAB-19 · 在复核暂缓后分配补查机会。

只有复核结果为 hold、草稿为 incomplete 且补查余量大于零，才考虑补查。
从 missing 按声明顺序选第一个获准且从未尝试的工具名。找不到则返回 None。
attempted 包括不可分享的尝试。allowed 由运行时提供。remaining 为非负整数。
提示　类比消息消费的死信处理。把重试过的记录和可消费的队列分开看。
复盘　如果只依据可见引用去重，受限日志可能通过什么路径重新进入分析上下文？
"""

from .team import Assessment

HOOK = "followup"


def solve(action: str, draft: Assessment, attempted: frozenset[str],
          allowed: frozenset[str], remaining: int) -> str | None:
    raise NotImplementedError("TODO LAB-19")


def check():
    draft = Assessment("incomplete", (), ("restart", "logs", "disk"))
    allowed = frozenset({"logs", "disk"})
    seen = frozenset({"logs"})
    assert solve("hold", draft, seen, allowed, 1) == "disk", "跳过越权和已尝试项"
    assert solve("hold", draft, frozenset(), allowed, 2) == "logs", "遵循缺失顺序"
    assert solve("hold", draft, seen, allowed, 0) is None, "预算耗尽"
    assert solve("hold", draft, allowed, allowed, 3) is None, "无新候选"
    assert solve("hold", draft, seen, frozenset(), 1) is None, "没有权限"
    for action in ("reject", "publish", "unknown"):
        assert solve(action, draft, seen, allowed, 1) is None, action
    conflict = Assessment("conflict", (1,), ("disk",))
    assert solve("hold", conflict, seen, allowed, 1) is None, "冲突不能靠补查消除"
