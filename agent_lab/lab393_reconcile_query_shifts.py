"""LAB-393 每次查询都可能匹配，一整批也能同时成立吗？

rows 是 (证据编号, LAB-392 的 QueryMatch) 元组。关联记录属于同一服务、
同一对有序时钟，使用相同的原始校正范围。整批期间时钟偏移恒定。
编号为可信非空字符串，匹配结果已核验。同一编号重复且内容相同只算一次，
内容不一致抛 ValueError。先检查全部重复记录，包括 unrelated。

返回 ShiftVerdict，未指定的字段取默认值，按以下优先级处理。
1. 有 impossible 时返回 conflict，witnesses 仅含其中字典序最小的编号。
2. 忽略 unrelated。若没有剩余证据则返回 no_data。
3. certain 与 possible 都提供闭区间。若有共同可行的相对校正量，返回
   aligned，lower 和 upper 是共同范围的两端。相等时仍然成立。
4. 无共同解则返回 conflict，witnesses 依次为提供最大下界和最小上界
   的编号。每一端平局时独立取字典序最小者。不能按到达顺序挑第一对冲突。

时间复杂度要求期望 O(n)，不可逐毫秒或两两枚举。提示：类比 Go 服务
汇总散落在多条日志中的约束，给每条边界保留来源。
复盘：冲突能证明记录无法共存，是否足以断定某一侧时钟一定有问题？
"""

from itertools import permutations

from .joint_diagnosis import QueryMatch, ShiftVerdict

HOOK = "reconcile_query_shifts"


def solve(rows: tuple[tuple[str, QueryMatch], ...]) -> ShiftVerdict:
    raise NotImplementedError("TODO LAB-393")


def check():
    skip = ("skip", QueryMatch("unrelated"))
    wide = ("wide", QueryMatch("certain", -10**15, 10**15))
    left = ("m", QueryMatch("possible", -8, -1))
    right = ("n", QueryMatch("possible", -1, 7))
    bad = QueryMatch("impossible")
    assert solve(()) == solve((skip,)) == ShiftVerdict("no_data")
    assert solve((wide, skip)) == ShiftVerdict("aligned", -10**15, 10**15)
    assert solve((left, left, wide, right)) == ShiftVerdict("aligned", -1, -1)
    assert solve((left, ("p", QueryMatch("possible", -5, 3)))) == ShiftVerdict("aligned", -5, -1)
    high = ("z", QueryMatch("possible", 2, 9))
    tie = ("b", QueryMatch("possible", 2, 4))
    low = ("a", QueryMatch("possible", -3, -1))
    for order in permutations((high, tie, low, left)):
        assert solve(order) == ShiftVerdict("conflict", witnesses=("b", "a"))
        assert solve((*order, ("y", bad), ("x", bad))) == ShiftVerdict("conflict", witnesses=("x",))
    for conflicting in ((left, ("m", bad)), (skip, ("skip", wide[1]))):
        try:
            solve((("i", bad), *conflicting))
        except ValueError:
            continue
        raise AssertionError("不能因已发现冲突就跳过同编号记录检查")
