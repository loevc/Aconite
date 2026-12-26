"""LAB-74 · 处理同一任务的新回答，区分不修改、清除和取消。

current 是上一轮偏好或已取消的 None。按输入顺序应用 edits，field 只会是
service、tool 或 cancel。普通字段的 values 替换之前整个集合，None 表示移除
该字段，空集合必须保留，未提及的字段不变。返回新的字典，不能修改输入。
遇到 cancel 或任务已取消，结果为 None，后续回答不得复活任务。
提示　类比 Java PATCH 请求，识别字段缺席、显式清空和新值三种情况。
复盘　为什么需要在筛选候选之前处理同一批次的全部修改？
"""

from .clarify import Edit

HOOK = "revise"


def solve(current: dict[str, frozenset[str]] | None,
          edits: tuple[Edit, ...]) -> dict[str, frozenset[str]] | None:
    raise NotImplementedError("TODO LAB-74")


def check():
    x, y = frozenset({"x"}), frozenset({"y"})
    old = {"service": x, "tool": y}
    change = Edit("service", y)
    assert solve(old, (change,)) == {"service": y, "tool": y}
    assert solve(old, (change, Edit("service", x), Edit("tool"))) == {"service": x}
    assert solve({}, (Edit("tool"), Edit("service", frozenset()))) == {"service": frozenset()}
    assert solve(old, (change, Edit("cancel"), change)) is None
    assert solve(None, (change,)) is None
    same = solve(old, ())
    assert same == old and same is not old
    assert old == {"service": x, "tool": y}, "历史快照被修改"
