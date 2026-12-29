"""LAB-328 从过滤后的诊断证据回到原始工单编号。

slots 按工单展示顺序排列。每项为 (稳定编号, LAB-327 的观察或 None)。
先验证全部编号为互不重复的正整数，排除 bool。即使观察不可见也要检查编号。
非法时在调用 weigh 前抛 ValueError。

去掉 None 和 trace 不匹配的观察，保持顺序，内容相等的两项也不能合并。
没有可见观察则直接返回 ("insufficient", ())。否则仅调用一次 weigh(trace,
可见观察元组)，不传工单编号、空位或内部字段。回调异常原样传播。

回调返回 (标签, 一基引用序号元组)。supported 和 conflict 各需两个引用，
symptom 需一个，insufficient 需零个。未知标签、数量错误、非元组引用、
非整数（含 bool）、重复或越界引用都抛 ValueError，不能输出部分答案。
保留标签和引用顺序，把位置换回原始稳定编号，返回 (标签, 编号元组)。
证据语义由 LAB-300 判断，本题只负责过滤与引用转换。

提示：类比 Java 分页查询中展示 ID 与数组下标的区别。注意 Python 的负下标。
复盘：若两个不同工单条目内容恰好相同，用 Finding 做字典键会丢失什么？
"""

from collections.abc import Callable
from unittest.mock import Mock

from .report_verdict import Finding

HOOK = "remap_verdict"
Verdict = tuple[str, tuple[int, ...]]


def solve(trace: str, slots: tuple[tuple[int, Finding | None], ...],
          weigh: Callable[[str, tuple[Finding, ...]], Verdict]) -> Verdict:
    raise NotImplementedError("TODO LAB-328")


def check():
    timeout = Finding("q", "client", "timeout")
    old = Finding("old", "gw", "drop")
    drop, rule = Finding("q", "gw", "drop"), Finding("q", "audit", "rule")
    slots = ((8, None), (64, rule), (12, old), (5, drop), (33, drop))
    forbidden = Mock(side_effect=AssertionError("不能调用归因器"))
    for bad in (8, 64, 0, -1, True, 1.5, "7"):
        try:
            solve("q", (*slots, (bad, None)), forbidden)
        except ValueError:
            continue
        raise AssertionError("不可见条目的编号也必须验证")
    assert solve("q", ((9, old), (3, None)), forbidden) == ("insufficient", ())
    assert solve("q", (), forbidden) == ("insufficient", ())
    weigh = Mock(return_value=("supported", (3, 1)))
    assert solve("q", slots, weigh) == ("supported", (33, 64))
    weigh.assert_called_once_with("q", (rule, drop, drop))
    for label, refs, ids in (("symptom", (1,), (90,)), ("insufficient", (), ()),
                             ("conflict", (2, 3), (7, 11))):
        items = ((90, timeout), (7, drop), (11, Finding("q", "probe", "pass")))
        assert solve("q", items, Mock(return_value=(label, refs))) == (label, ids)
    for verdict in (("other", ()), ("supported", (1,)), ("conflict", (1, 1)),
                    ("symptom", (0,)), ("symptom", (4,)), ("symptom", (True,)),
                    ("symptom", (2.0,)), ("symptom", [1]), ("insufficient", (1,))):
        try:
            solve("q", slots, Mock(return_value=verdict))
        except ValueError:
            continue
        raise AssertionError(f"应拒绝非法引用 {verdict}")
    fault = OSError("归因中断")
    try:
        solve("q", slots, Mock(side_effect=fault))
    except OSError as exc:
        assert exc is fault
    else:
        raise AssertionError("回调异常必须传播")
