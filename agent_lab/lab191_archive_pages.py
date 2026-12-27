"""LAB-191 预算有限，购买哪几页监测记录？

至多十二页，页名唯一，价格为正，预算为非负整数。widths 是每个请求的增益区间宽度，
非负整数，未列出的请求按零算。每页能完全消除所列请求的不确定性，重叠只计一次。
选总价不超过预算且消除总宽度最大的组合。并列先选总价低、再选页数少、
最后按排序后的页名元组字典序取最小者。返回升序页名元组，允许空选。

提示：类比 Go 中按批次预取数据。两个批次共享的键会怎样影响下一批的价值？
复盘：为什么先拿覆盖最多请求的页可能挡住更好的组合？
"""

from .archive_review import PAGES, Page

HOOK = "archive_pages"


def solve(pages: tuple[Page, ...], widths: dict[str, int], budget: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-191")


def check():
    weights = {f"r{i}": 3 for i in range(1, 9)}
    assert solve(PAGES, weights, 4) == ("b", "c")
    assert solve(PAGES[::-1], weights, 2) == ("a",)
    assert solve(PAGES, {"r1": 5}, 4) == ("d",)
    assert solve(PAGES, {"r8": 7, "r1": 1}, 2) == ("c",)
    assert solve(PAGES, {}, 8) == ()
    assert solve(PAGES, weights, 0) == ()
    pages = (Page("a", 1, frozenset("x")), Page("b", 1, frozenset("y")),
             Page("z", 2, frozenset("xy")))
    assert solve(pages, {"x": 1, "y": 1}, 2) == ("z",)
