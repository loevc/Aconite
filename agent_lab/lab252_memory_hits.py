"""LAB-252 检索命中的旧摘要是否可以整条复用？

current 来自 251。hits 已按相关性从高到低排序，key 唯一，refs 是完整来源清单。
仅当命中项和每个来源都属于 owner、清单非空且不重复 slot、所有来源均为当前
有效版本（version 和非空 source 都匹配）时可选。不能裁剪混合摘要。
按输入顺序贪心选择，已选过的 slot 不再重复使用。只要与已选项共享一个 slot，
就跳过整个候选。跳过的候选不占槽位，不消耗名额。最多选 limit 项（非负整数），
返回按选取顺序排列的编号元组。输入只读，策略不接触正文。

提示：类比 Java 的批量校验。整项通过之前，不要把局部通过的字段写入已使用集合。
复盘：一条摘要包含两个偏好，为什么不能简单过滤掉其中一个来源编号继续使用正文？
"""

from dataclasses import replace

from .memory_forget import AGAIN, INDEX, LANG, LANGUAGE, LIN, MIXED, OTHER, STYLE, TABLE, Head, Hit, Owner

HOOK = "memory_hits"


def solve(owner: Owner, current: dict[str, Head], hits: tuple[Hit, ...], limit: int) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-252")


def check():
    old = {"style": Head(1, "m1"), "language": Head(1, "m2")}
    assert solve(LIN, old, INDEX, 2) == ("summary-v1",)
    assert solve(LIN, old, INDEX, 0) == ()
    assert solve(LIN, {**old, "style": Head(2, None)}, INDEX, 1) == ("lang",)
    assert solve(LIN, {**old, "style": Head(3, "m3")}, INDEX, 2) == ("summary-v3",)
    assert solve(LIN, old, (LANGUAGE, MIXED, TABLE), 2) == ("lang", "table")
    assert solve(LIN, old, (LANGUAGE, MIXED, TABLE), 1) == ("lang",)
    invalid = ((), (LANG, LANG), (LANG, AGAIN), (replace(STYLE, source="m9"),),
               (replace(STYLE, version=2),), (replace(STYLE, owner=OTHER.owner),))
    for refs in invalid:
        assert solve(LIN, old, (Hit("bad", LIN, refs), TABLE, LANGUAGE), 2) == ("table", "lang")
    assert solve(LIN, old, (replace(TABLE, owner=OTHER.owner),), 1) == ()
    assert solve(LIN, {"style": Head(2, None)}, (Hit("deleted", LIN, (replace(STYLE, version=2, source=None),)),), 1) == ()
