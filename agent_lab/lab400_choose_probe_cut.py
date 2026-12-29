"""LAB-400 用一次探测减少不确定性

已核验 mixed 结论，只允许一次只读探测。每条 (唯一名称, 切点, 正成本)
会回答“真实偏移是否 <= 切点”。domain 为 395 的整数闭区间序列。
只考虑成本不超过 budget 且两种答案都可能的探测。按最坏剩余整数个数、
成本、名称依次升序选择，返回原探测元组，无可选项返回 None。输入可信。

提示：先算切点两侧各有多少可行整数。不要展开大区间，注意空洞与负值。
复盘：这个目标是否保证一次探测后判定就不再是 mixed？
"""

HOOK = "choose_probe_cut"


def solve(domain: tuple[tuple[int, int], ...], probes: tuple[tuple[str, int, int], ...],
          budget: int) -> tuple[str, int, int] | None:
    raise NotImplementedError("TODO LAB-400")


def check():
    d = ((-3, -1), (2, 3))
    probes = (("a", -3, 1), ("b", -2, 3), ("c", -1, 2), ("d", 3, 1))
    assert solve(d, probes, 2) == probes[2]
    assert solve(d, probes, 1) == probes[0]
    assert solve(d, probes, 0) is None
    assert solve((), probes, 4) is None
    assert solve(((0, 0),), probes, 4) is None
    assert solve(d, (("z", 0, 1), ("e", 1, 1)), 1) == ("e", 1, 1)
    assert solve(((-10**15, 10**15),), probes, 5) == probes[2]
