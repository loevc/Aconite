"""LAB-401 过滤过期探测回执

domain 来自 395，probe 为 400 选定的 (名称, 切点, 成本)。
回执为 (工单版本, 名称, 是否小于等于切点)。只认版本与名称都相同的行。
未收到有效行返回 None。相同答案幂等，矛盾答案抛 ValueError。
有答案时返回仍可能的最简整数闭区间元组，空元组表示与旧证据冲突。
输入类型可信。允许回放历史探测，因此切点可能在整个范围外。

提示：把 Go channel 中的迟到消息和有效的 False 分开处理。
"""

HOOK = "apply_probe_receipts"


def solve(domain: tuple[tuple[int, int], ...], probe: tuple[str, int, int], revision: int,
          receipts: tuple[tuple[int, str, bool], ...]) -> tuple[tuple[int, int], ...] | None:
    raise NotImplementedError("TODO LAB-401")


def check():
    d = ((-3, -1), (2, 3))
    p = ("mid", -2, 2)
    old = ((6, "mid", True), (7, "other", True))
    yes, no = (7, "mid", True), (7, "mid", False)
    assert solve(d, p, 7, old) is None
    assert solve(d, p, 7, (*old, no, no)) == ((-1, -1), (2, 3))
    assert solve(d, p, 7, (yes,)) == ((-3, -2),)
    assert solve(d, ("mid", 3, 1), 7, (no,)) == ()
    try:
        solve(d, p, 7, (yes, *old, no))
    except ValueError:
        return
    raise AssertionError("同一次探测的矛盾回执不能按到达顺序覆盖")
