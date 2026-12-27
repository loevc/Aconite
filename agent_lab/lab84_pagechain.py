"""LAB-84 · 在读取回执正文前验证快照和游标链。

pages 已按抓取顺序排列。首个 cursor 必须是 "start"，后续 cursor 必须
与前页 following 完全相同。所有 snapshot 必须相同。following 为 None
表示末页，末页之后不能再有页。任何 following 指回已经读取的游标（含本页）
都算循环，即使尚未抓取下一页。违反任一规则返回 invalid。
合法且读到末页返回 complete，其他合法前缀（含空输入）返回 partial。
标识符是非空、不透明的字符串。不要按名称排序或根据回执数量推断末页。
提示　类比 Go 客户端翻页，区分下一次请求的参数和已经访问过的游标。
复盘　为何不同快照中的成功与失败回执不能直接交给 LAB-83 判为冲突？
"""

from .reservation import Page

HOOK = "pagechain"


def solve(pages: tuple[Page, ...]) -> str:
    raise NotImplementedError("TODO LAB-84")


def check():
    first = Page("s", "start", "z", ())
    middle = Page("s", "z", "a", ())
    end = Page("s", "a", None, ())
    assert solve(()) == "partial"
    assert solve((first, middle)) == "partial", "空页也可能有下一页"
    assert solve((first, middle, end)) == "complete", "游标无需字典序递增"
    assert solve((Page("s", "start", None, ()),)) == "complete"
    for pages in ((end,), (first, end), (first, middle, end, first),
                  (first, Page("t", "z", None, ())),
                  (first, Page("s", "z", "z", ())),
                  (first, middle, Page("s", "a", "start", ()))):
        assert solve(pages) == "invalid", f"应拒绝 {pages}"
