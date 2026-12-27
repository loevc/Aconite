"""LAB-233 用户要的是原始诊断结果。如何复用观察并安排补查？

按 request 首次出现顺序去重。每个 Option 只进一组，各组内部保持请求顺序。
不在 allowed 的放入 denied。对获准项，只能复用 key 在 usable 中且 source 精确匹配
的原始观察，不用派生摘要。选轮次最新者，同轮取 key 字典序最小者，key 放入 reuse。
缺少可复用观察时，一次补查消耗一个名额，按请求顺序放入 fetch，超额的放入 deferred。
budget 为非负整数，usable 已由 232 验证，输入只读。本题只做计划，不调用工具。

提示：类比 Go 批量读取时的缓存命中和未命中。没有余额时，仍要继续检查后面的命中项。
复盘：为什么不能用一条包含日志的摘要替代用户点名要求的原始日志？
"""

from .clarify import Option
from .scope_history import FULL, LOG, NOTES, REQUEST, STATUS, WORKER, Inputs, Note

HOOK = "reply_inputs"


def solve(request: tuple[Option, ...], notes: tuple[Note, ...], usable: frozenset[str],
          allowed: frozenset[Option], budget: int) -> Inputs:
    raise NotImplementedError("TODO LAB-233")


def check():
    valid = frozenset(("fresh", "health", "update"))
    assert solve(REQUEST, NOTES, valid, FULL, 0) == Inputs(("fresh", "health"), (), (), ())
    assert solve(REQUEST, NOTES, valid - {"fresh"}, FULL, 0) == Inputs(("health",), (), (), (LOG,))
    assert solve(REQUEST, NOTES, valid - {"fresh"}, FULL, 1) == Inputs(("health",), (LOG,), (), ())
    assert solve((WORKER, LOG, STATUS, WORKER), (), frozenset(), FULL, 1) == Inputs((), (LOG,), (WORKER,), (STATUS,))
    assert solve(REQUEST, NOTES, valid, frozenset(), 5) == Inputs((), (), (LOG, STATUS), ())
    extra = NOTES + (Note("aaa", 1, LOG), Note("also", 3, LOG), Note("zzz", 3, LOG))
    assert solve((LOG,), extra, frozenset(n.key for n in extra), FULL, 1) == Inputs(("also",), (), (), ())
    assert solve((), NOTES, valid, FULL, 1) == Inputs((), (), (), ())
