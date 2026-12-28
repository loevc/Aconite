"""LAB-272 如果用户要求保留所有已选细节，怎样拆成可独立阅读的多条消息？

available 是合法选择，至少有一个必选项，最多 12 个已选可选项。budget 是每页
非负字节上限。每页用原语言和原格式，按原序保留所有必选项。已选可选项必须
按原序恰好出现一次，不得增删或拆开。存在可选项时每页至少一项可选内容；
只有必选项时只发一页。按 len(page_bytes(parts, page, style, number, total)) 计费，
页码从 1 开始，total 是最终总页数。无法完整发送返回 None，禁止只发前几页。

返回页数最少的 Selection 元组。页数相同时，在第一个分歧页优先放更多可选项。
提示：类比 Go 的批量推送，先假设一个总页数，再验证分组。注意 9 页与 10 页的页眉。
复盘：若只在最后一页标注不确定性，只收到第一页的用户可能误解什么？
"""

from .localized_report import EXTENDED, FULL, MINIMUM, Part, Selection, page_bytes

HOOK = "paginate_report"


def solve(parts: tuple[Part, ...], available: Selection, style: str, budget: int) -> tuple[Selection, ...] | None:
    raise NotImplementedError("TODO LAB-272")


def check():
    def page(*keys):
        return Selection("中文", ("finding", *keys, "limit"))

    assert solve(EXTENDED, FULL, "列表", 132) == (FULL,)
    assert solve(EXTENDED, FULL, "列表", 113) == (page("detail", "volume"), page("probe"))
    assert solve(EXTENDED, FULL, "列表", 102) == (page("detail"), page("volume", "probe"))
    assert solve(EXTENDED, FULL, "列表", 101) == (page("detail"), page("volume"), page("probe"))
    assert solve(EXTENDED, FULL, "列表", 90) is None
    assert solve(EXTENDED, MINIMUM, "表格", 84) == (MINIMUM,)
    assert solve(EXTENDED, MINIMUM, "表格", 83) is None
    assert solve(EXTENDED, page("probe"), "列表", 999) == (page("probe"),)
    parts = (Part("main", True, None, "Maybe"), *(Part(str(i), False, None, "abc") for i in range(10)))
    all_keys = Selection("英文", tuple(p.key for p in parts))
    singles = tuple(Selection("英文", ("main", str(i))) for i in range(10))
    cap = len(page_bytes(parts, singles[-1], "列表", 10, 10))
    assert solve(parts, all_keys, "列表", cap) == singles
    assert solve(parts, all_keys, "列表", cap - 1) is None
