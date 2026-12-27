"""LAB-160 · 给同一结论找出所有不可再删的证据组合。

facts 最多有 10 个原始证据 ID。supports 接收其 frozenset 子集，返回
目标结论是否成立。判定确定且单调，增加有效证据不会让已成立的结论失效。
返回所有能支持结论且删除任一元素后就不能支持的组合，组合类型为 frozenset。
按元素数升序，同大小按组内 ID 排序后的字典序排列，返回不重复的元组。
无解返回 ()。允许空集合本身就能支持目标。每个子集至多询问一次，
已知某个组合能支持结论后，不再询问它的超集。
提示　对照 LAB-139。这里需要保留较长但不包含其他充分组合的替代路径。
复盘　如果新证据能推翻旧结论，哪些搜索优化还成立？
"""

from collections.abc import Callable

HOOK = "minimal_supports"
Facts = frozenset[str]


def solve(facts: Facts, supports: Callable[[Facts], bool]) -> tuple[Facts, ...]:
    raise NotImplementedError("TODO LAB-160")


def check():
    facts = frozenset("abcd")
    asked, passed = set(), set()

    def test(group):
        assert isinstance(group, frozenset) and group <= facts
        assert group not in asked and not any(p < group for p in passed), "重复核验或无效扩展"
        asked.add(group)
        if "d" in group or {"a", "b"} <= group or {"a", "c"} <= group:
            passed.add(group)
            return True
        return False

    assert solve(facts, test) == (frozenset("d"), frozenset("ab"), frozenset("ac"))
    assert solve(facts, lambda _: False) == ()
    assert solve(frozenset(), lambda _: True) == (frozenset(),)
    assert solve(facts, lambda group: group == facts) == (facts,)
