"""LAB-390 报告交付前撤回部分引用权限，如何重新选证？

holders 是可用于内部核验的完整排名，result 是 LAB-388 的可信调查结果，
target_bp 是同一目标。allowed 是交付瞬间可公开引用的请求编号集合。
本题只返回可交付的证明或 None，不发送、不补查、不修改内部记录。

原 verdict 若为 unknown 或 no_data，直接返回 None。否则从 result.reports
中过滤出既在排名内又在 allowed 中的回执，按首次出现顺序去重。输入中
同一排名内编号的重复记录已核对为一致。过滤后为空时不调用 cite，返回 None。

调用一次可信 LAB-389 策略 cite(完整 holders, 可用回执元组, target_bp)。
原样传播异常。只有新证明与原确定结论相同，且 sources 非空、无重复、
全部来自本次传入的回执，才返回这份新证明。其余一律返回 None。禁止
把原调查的精确范围、超时清单或费用附加到公开结果中。

提示：类比 Java 服务生成不同权限的响应 DTO。可用证据改变后，检查
哪些统计量仍由完整清单决定。复盘：直接从缓存报告中删掉一条引用，
为什么仍可能让读者推断出已经撤回的信息？
"""

from collections.abc import Callable
from dataclasses import replace
from unittest.mock import Mock

from .pool_trace import HolderTime, WaitCitation, WaitCoverage, WaitEvidence, WaitInvestigation

HOOK = "release_pool_report"


def solve(holders: tuple[HolderTime, ...], result: WaitInvestigation, target_bp: int,
          allowed: frozenset[str], cite: Callable) -> WaitCitation | None:
    raise NotImplementedError("TODO LAB-390")


def check():
    rows = (HolderTime("a", 5, 0, 5), HolderTime("b", 3, 0, 3), HolderTime("c", 2, 0, 2))
    a = ("a", WaitEvidence(5, 0, 0, 0))
    b = ("b", WaitEvidence(3, 0, 0, 0))
    c = ("c", WaitEvidence(2, 0, 0, 0))
    extra = ("other", a[1])
    result = WaitInvestigation(WaitCoverage("met", 10, 10, 10), 0, (), (), (extra, c, a, c, b))
    allowed = frozenset({"b", "c", "other"})
    proof = WaitCitation("met", ("b", "c"), 5, 10)
    cite = Mock(return_value=proof)
    assert solve(rows, result, 5000, allowed, cite) == proof
    cite.assert_called_once_with(rows, (c, b), 5000)
    for invalid in (replace(proof, verdict="below"), replace(proof, verdict="unknown"),
                    replace(proof, sources=()), replace(proof, sources=("a",)),
                    replace(proof, sources=("b", "b")), replace(proof, sources=("other",))):
        assert solve(rows, result, 5000, allowed, Mock(return_value=invalid)) is None
    unused = Mock(side_effect=AssertionError("没有可交付依据"))
    assert solve(rows, result, 5000, frozenset({"other"}), unused) is None
    pending = WaitInvestigation(WaitCoverage("unknown", 10, 3, 10, ("a", "c")), 0, (), (), (b,))
    assert solve(rows, pending, 5000, allowed, unused) is None
    low = replace(result, coverage=WaitCoverage("below", 10, 0, 5, ("b", "c")),
                  reports=(("a", WaitEvidence(0, 5, 0, 0)),))
    negative = WaitCitation("below", ("a",), 0, 5)
    assert solve(rows, low, 6000, frozenset({"a"}), Mock(return_value=negative)) == negative
    error = RuntimeError("核验失败")
    try:
        solve(rows, result, 5000, allowed, Mock(side_effect=error))
    except RuntimeError as exc:
        assert exc is error
    else:
        raise AssertionError("不能回退到旧报告")
