"""LAB-219 一次复制能否在共享额度内完成？

scope 为有序且唯一的授权卷名，space.free 按此顺序给出剩余 MiB，quota 为共享剩余额度。
初始数值合法且非负。choice.writes 是 (卷名, MiB) 的元组，允许同卷多条或空方案。
每个副本全额消耗空间和共享额度。整批可行时返回扣减后的 Space，允许恰好用完。
任一卷空间或总额度不足则返回 None。未知卷、数量非正或不是严格整数（包括 bool）
均抛 ValueError，优先于资源不足。输入只读，不进行任何真实写入。

提示：像 Java 批量库存预占一样，检查重复明细的合计，并分清数据错误和库存不足。
复盘：同一份数据落在两个卷上，为什么不能只扣一次共享额度？
"""

from .write_quota import Choice, Space

HOOK = "reserve_write"


def solve(scope: tuple[str, ...], space: Space, choice: Choice) -> Space | None:
    raise NotImplementedError("TODO LAB-219")


def check():
    names = ("z", "a")
    start = Space((2, 4), 4)
    assert solve(names, start, Choice("skip", ())) == start
    assert solve(names, start, Choice("x", (("z", 1), ("a", 2), ("z", 1)))) == Space((0, 2), 0)
    assert solve(names, start, Choice("x", (("z", 1), ("z", 2)))) is None
    assert solve(names, start, Choice("x", (("z", 2), ("a", 3)))) is None
    for bad in (("c", 1), ("a", True), ("z", 0), ("a", -1), ("z", 1.0)):
        try:
            solve(names, start, Choice("bad", (("z", 5), bad)))
        except ValueError:
            continue
        raise AssertionError("非法明细不能被额度不足掩盖")
