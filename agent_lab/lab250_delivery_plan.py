"""LAB-250 综合演练：纠错结束后，哪些内容可以交付？

states 是本次请求的全部 (唯一调用编号, 状态)，按发出顺序排列。状态取 ok、timeout、
omitted、conflict。verified 表示整批引用通过最终核验。allowed 是交付时仍连续获准的
编号集合，可能含其他任务编号。仅保留本批中获准的项，保持顺序。ok 在核验成功时
用 quote，核验失败时用 raw（运行器直接取可见原文）。其他状态原样作为交付方式。
items 为 (编号, 交付方式) 元组的元组。coverage 相对于最初所有请求计算：没有任何
获准的 ok 为 none，全部请求都获准且为 ok 才是 full，其他为 partial。输入只读。
策略仅选择交付方式，不接收正文。拒绝或省略的内容不能借助保底答复恢复。

提示：类比 Java 后端的投影对象。先区分原始请求、可展示项和能提供正文的项。
复盘：如果只在过滤后的结果上计算覆盖率，撤销部分权限后用户会看到什么误导？
"""

from .answer_run import ALL, ONLY_STATUS, Delivery

HOOK = "delivery_plan"


def solve(states: tuple[tuple[str, str], ...], verified: bool, allowed: frozenset[str]) -> Delivery:
    raise NotImplementedError("TODO LAB-250")


def check():
    both = (("r2", "ok"), ("r1", "ok"))
    assert solve(both, True, ALL) == Delivery("full", (("r2", "quote"), ("r1", "quote")))
    assert solve(both, False, ONLY_STATUS) == Delivery("partial", (("r1", "raw"),))
    assert solve(both, True, frozenset()) == Delivery("none", ())
    assert solve((), True, ALL) == Delivery("none", ())
    for state in ("conflict", "omitted", "timeout"):
        mixed = (("r2", "ok"), ("r1", state))
        assert solve(mixed, False, ALL) == Delivery("partial", (("r2", "raw"), ("r1", state)))
        assert solve(mixed, True, ONLY_STATUS | {"other"}) == Delivery("none", (("r1", state),))
    assert solve((("x", "ok"),), False, frozenset(("x", "z"))) == Delivery("full", (("x", "raw"),))
