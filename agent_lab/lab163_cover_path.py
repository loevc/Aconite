"""LAB-163 · 找到能补齐任意一条路径的最低价工具组合。

groups 是 LAB-162 返回的候选缺项。tools 最多 12 项，名称唯一，价格为
正整数，offers 为成功时可能取得的证据集合。每个工具最多选一次。
工具产出的并集必须包含至少一组全部缺项，总价不得超过非负预算。
先比较总价，再比较调用个数，最后按升序排列的工具名元组做字典序决胜。
返回最优名称元组。已具备依据返回 ()，不存在可行方案返回 None。
提示　类比 Go 批量接口的组合报价，同一工具提供的两项证据只收费一次。
复盘　执行过程中，哪些情况会使下一次调用偏离这份计划？
"""

from .recheck import Probe

HOOK = "cover_path"


def solve(groups: tuple[frozenset[str], ...], tools: tuple[Probe, ...],
          budget: int) -> tuple[str, ...] | None:
    raise NotImplementedError("TODO LAB-163")


def check():
    a, b, both, c = map(frozenset, ("a", "b", "ab", "c"))
    tools = (Probe("z", 1, a), Probe("b", 1, b), Probe("all", 3, both), Probe("m", 2, c))
    assert solve((both,), tools, 3) == ("b", "z"), "先比总价，再比次数"
    assert solve((both, c), tools, 2) == ("m",)
    assert solve((both,), tools + (Probe("u", 2, both), Probe("t", 2, both)), 2) == ("t",)
    assert solve((both,), tools, 1) is None
    assert solve((a | c,), tools[:3], 10) is None
    assert solve((), tools, 10) is None
    assert solve((frozenset(),), (), 0) == ()
    assert solve((a | b | c,), (Probe("x", 2, both), Probe("y", 2, b | c)), 4) == ("x", "y")
