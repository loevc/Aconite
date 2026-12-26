"""LAB-58 · 让历史证据影响诊断顺序，不赋予它工具权限。

ranked 是本轮融合结果，ID 唯一。tags 是由运行时维护的来源到工具名元组的映射，
不是笔记正文。输出字典包含 allowed 的所有工具，未得分者为 0，不得出现其他名字。
长度为 n 的排名中，第 1 条贡献 n 分，依次递减到 1 分。每个来源对同一工具
最多贡献一次；跨来源分值累加。没有标签的来源也占排名位置。不要修改输入。
提示　类比搜索引擎中的字段加权。先分别计算每篇文档能为哪些工具投票。
复盘　若某一主题有许多重复笔记，这种累加方式会偏向哪些工具？如何判断是否改善了诊断？
"""

HOOK = "boost"


def solve(ranked: tuple[str, ...], tags: dict[str, tuple[str, ...]],
          allowed: frozenset[str]) -> dict[str, int]:
    raise NotImplementedError("TODO LAB-58")


def check():
    tags = {"a": ("logs", "logs", "restart"), "b": ("disk", "logs"), "c": ("status",)}
    original = tags.copy()
    allowed = frozenset({"logs", "disk", "status"})
    assert solve(("a", "other", "b"), tags, allowed) == {"logs": 4, "disk": 1, "status": 0}, "来源去重"
    assert solve(("b", "a"), tags, allowed) == {"logs": 3, "disk": 2, "status": 0}, "跨来源累加"
    assert solve((), tags, allowed) == {"logs": 0, "disk": 0, "status": 0}, "无召回"
    assert solve(("c",), tags, frozenset()) == {}, "无可用工具"
    assert tags == original, "不得修改标签"
