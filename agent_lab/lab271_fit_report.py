"""LAB-271 在有限消息空间内，怎样让诊断报告覆盖更多不同证据？

available 是已通过本地化的合法选择。只能删去其中的可选项，不改变语言、格式或顺序。
按 len(payload(parts, candidate, style)) 计费，包含引用、表头与换行。预算是非负整数。
若必选项也放不下返回 None。否则按以下优先级选择可发送的 Selection：
1. 整篇报告覆盖的不同证据编号最多，同一编号重复出现只算一次。
2. 覆盖数相同时保留更多内容项。
3. 仍相同时，按原顺序看第一个选择不同的内容项，保留它的方案优先。

提示：最多 10 个可选项。像 Go 后端做小规模组合搜索一样，可借助位掩码枚举候选。
复盘：如果只按每项引用数量排序，遇到已在结论出现过的证据会发生什么？
"""

from .localized_report import EXTENDED, FULL, MINIMUM, Part, Selection, payload

HOOK = "fit_report"


def solve(parts: tuple[Part, ...], available: Selection, style: str, budget: int) -> Selection | None:
    raise NotImplementedError("TODO LAB-271")


def check():
    base = len(payload(EXTENDED, MINIMUM, "列表"))
    assert solve(EXTENDED, FULL, "列表", base) == MINIMUM
    assert solve(EXTENDED, FULL, "列表", base - 1) is None
    assert solve(EXTENDED, FULL, "表格", base) is None
    assert solve(EXTENDED, MINIMUM, "段落", 999) == MINIMUM
    cap = len(payload(EXTENDED, FULL, "列表"))
    assert solve(EXTENDED, FULL, "列表", cap) == FULL
    assert solve(EXTENDED, FULL, "列表", cap - 1) == Selection("中文", ("finding", "volume", "probe", "limit"))
    parts = (Part("root", True, None, "Maybe", (1,)),
             Part("z", False, None, "Z", (2,)), Part("a", False, None, "A", (3,)),
             Part("both", False, None, "Longer text", (2, 3)))
    all_keys = Selection("英文", ("root", "z", "a", "both"))
    first = Selection("英文", ("root", "z"))
    assert solve(parts, all_keys, "列表", len(payload(parts, first, "列表"))) == first
    wide = Selection("英文", ("root", "both"))
    assert solve(parts, all_keys, "列表", len(payload(parts, wide, "列表"))) == Selection("英文", ("root", "z", "a"))
