"""LAB-389 全池等待证据覆盖率已知，最少引用哪些回执能让读者复核结论？

holders、reports 和 target_bp 已通过 LAB-387 校验。完整排名始终随报告
提供。清单外的回执忽略，重复回执只算一次。沿用 LAB-387 的四种结论。
每份引用成本相同，目标是用最少的不同回执证明 met 或 below。

只引用部分请求时，未引用请求的可确认时间恢复为零至其全部非查询持有
时长。全池分母始终不变。返回 WaitCitation，verdict 是原结论，sources
为选中的请求编号，minimum_ms 和 maximum_ms 是只凭这些引用能推出的
上下界。达到阈值含等号，低于阈值必须严格小于。用整数精确比较。

若有多个最短证明，met 优先选下界最大的，below 优先选上界最小的。
仍平局时选排名下标元组字典序最小的。输出编号按 holders 的原排名顺序。
unknown 或 no_data 不给出确定性证明，sources 为空，范围为零到全池
非查询总时长。这里的范围仅用于复核引用，完整调查记录继续保留。

最多十万条请求，不能枚举所有子集。提示：类比 Java 报表的证据摘要，
分别考虑每条回执能提升多少下界、压低多少上界。复盘：证明覆盖率不足
与证明线程没有阻塞，为什么需要不同的证据？
"""

from itertools import permutations

from .pool_trace import HolderTime, WaitCitation, WaitEvidence

HOOK = "cite_wait_verdict"


def solve(holders: tuple[HolderTime, ...], reports: tuple[tuple[str, WaitEvidence], ...],
          target_bp: int) -> WaitCitation:
    raise NotImplementedError("TODO LAB-389")


def check():
    rows = (HolderTime("z", 9, 3, 6), HolderTime("b", 5, 1, 4), HolderTime("a", 4, 0, 4))
    z = ("z", WaitEvidence(2, 4, 0, 0))
    b = ("b", WaitEvidence(4, 0, 0, 0))
    a = ("a", WaitEvidence(2, 0, 1, 1))
    other = ("other", WaitEvidence(100, 0, 0, 0))
    for order in permutations((z, b, a)):
        reports = (*order, b, other)
        assert solve(rows, reports, 4000) == WaitCitation("met", ("z", "b"), 6, 10)
        assert solve(rows, reports, 5000) == WaitCitation("met", ("z", "b", "a"), 8, 8)
        assert solve(rows, reports, 6000) == WaitCitation("below", ("z", "a"), 4, 8)
        assert solve(rows, reports, 8000) == WaitCitation("below", ("z",), 2, 10)
    assert solve(rows, (z, b), 5000) == WaitCitation("unknown", (), 0, 14)
    assert solve(rows, (b,), 1) == WaitCitation("met", ("b",), 4, 14)
    assert solve((), (), 1) == WaitCitation("no_data", (), 0, 0)
    n = 10**18
    large = (HolderTime("x", 2*n+1, 0, 2*n+1),)
    assert solve(large, (("x", WaitEvidence(n, n+1, 0, 0)),), 5000) == WaitCitation("below", ("x",), n, n)
    even = (HolderTime("a", 5, 0, 5), HolderTime("b", 5, 0, 5))
    none = WaitEvidence(0, 5, 0, 0)
    assert solve(even, (("a", none), ("b", none)), 5000) == WaitCitation("below", ("a", "b"), 0, 0)
