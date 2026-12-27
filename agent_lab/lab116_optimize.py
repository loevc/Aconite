"""LAB-116 · 在有限预算内选择让整张工单最快完成的优化组合。

options 有至多 10 个互不重复的 (名称, 正整数价格)，budget 是非负整数。
每项至多选一次。measure 接受按原始顺序排列的名称元组，返回该组合下整张工单
的完成毫秒数。只能传入预算可承受的组合，允许空元组。回调确定且无副作用。
返回耗时最短的组合；平局按总价格较低、再按原始下标元组字典序较小决胜。
单项优化可能没有收益，但合起来可能有效。不能直接将单项节省的时间相加。
提示　像 Go 基准测试一样把每种配置交给同一测量函数。小规模可用 itertools。
复盘　若测量来自真实环境，怎样避免因为某次机器空闲而选错方案？
"""

from collections.abc import Callable

HOOK = "optimize"


def solve(options: tuple[tuple[str, int], ...], budget: int,
          measure: Callable[[tuple[str, ...]], int]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-116")


def check():
    options = (("z", 2), ("a", 2), ("b", 3))
    times = {(): 10, ("z",): 10, ("a",): 10, ("b",): 8, ("z", "a"): 6}
    assert solve(options, 4, times.__getitem__) == ("z", "a"), "两个零收益单项组合后更优"
    assert solve(options, 3, lambda keys: {(): 10, ("z",): 9, ("a",): 9, ("b",): 9}[keys]) == ("z",)
    assert solve(options, 4, lambda _: 10) == (), "相同耗时不花钱"
    assert solve(options, 0, {(): 10}.__getitem__) == ()
    assert solve((), 4, {(): 10}.__getitem__) == ()
    assert solve((("x", 3), ("y", 1)), 3, lambda keys: 1 if keys else 2) == ("y",)
