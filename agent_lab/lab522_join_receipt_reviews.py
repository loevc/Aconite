"""LAB-522 多个执行器乱序回传复核结果，怎样让每种合并顺序都得到同一结论？

同一报告、引用和核验策略，共用一个版本序列。每个输入是 LAB-521
的结果或先前合并出的摘要。None 表示未取得稳定版本，不能覆盖已有
信息。其余输入为 (非负偶数版本号, 结论)。版本号越大越新，旧版本
不再参与判断。输入均合法。无需完成 LAB-521。

结论为 ("verified", None)、("gap", 档位)、("unknown", 档位)
或合并产生的 ("conflict", None)。同一版本的证据固定，核验过程
确定，因此完整结论必须一致，包括档位。若不一致就标记冲突，重复
投递不能消除该版本的冲突。新版本即便证据不足也能取代旧版冲突。

返回一个可再次合并的摘要。提示　把它想成 Java 并行流的 reduce，
先画出同一版本下的合并表。复盘　交换律、结合律、幂等律分别让
系统能容忍怎样的投递和分批方式？
"""

from itertools import product

HOOK = "join_receipt_reviews"
Summary = tuple[int, tuple[str, int | None]] | None


def solve(left: Summary, right: Summary) -> Summary:
    raise NotImplementedError("TODO LAB-522")


def check():
    base = (0, ("verified", None))
    ok = (4, ("verified", None))
    gap = (4, ("gap", 0))
    other = (4, ("gap", 1))
    missing = (4, ("unknown", 0))
    conflict = (4, ("conflict", None))
    fresh = (6, ("unknown", 1))
    samples = (None, base, ok, gap, other, missing, conflict, fresh)
    for item in samples:
        assert solve(None, item) == item
        assert solve(item, item) == item
        assert solve(item, fresh) == fresh
    assert solve(base, gap) == gap
    assert solve(ok, gap) == conflict
    assert solve(gap, other) == conflict
    assert solve(gap, missing) == conflict
    assert solve(conflict, ok) == conflict
    for a, b in product(samples, repeat=2):
        assert solve(a, b) == solve(b, a), ("交换律", a, b)
        for c in samples:
            assert solve(solve(a, b), c) == solve(a, solve(b, c)), ("结合律", a, b, c)
