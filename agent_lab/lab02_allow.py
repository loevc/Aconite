"""LAB-02 · 注册过的工具能在本工单执行吗？

本工单只读，限 status、logs、disk。仅当名称精确匹配且在 available 中才返回 True。
其他一律 False，禁止自动去空格或忽略大小写。available 可能包含写工具。
提示　类似 Spring 拦截器，考虑部署能力与当前工单授权的交集。
复盘　如果后续新增 restart，为什么旧工单的权限不应改变？
"""

HOOK = "allow"


def solve(tool: str, available: frozenset[str]) -> bool:
    raise NotImplementedError("TODO LAB-02")


def check():
    registry = frozenset({"logs", "status", "disk", "restart", "Logs", " disk"})
    for tool in ("logs", "status", "disk"):
        assert solve(tool, registry) is True, tool
        assert solve(tool, registry - {tool}) is False, "未部署 " + tool
    for tool in ("restart", "Logs", " disk", "", "unknown"):
        assert solve(tool, registry) is False, "越权 " + tool
