"""LAB-507 模型给出一份账单分布，能证明声称的迁移量可达吗？

width 位键按无符号整数编号，每批每键最多一张账单。moves 是已验证
的 (批号, 源分片, 目标分片, 二进制前缀, 覆盖键数) 元组，同批迁移
前缀互不重叠。counts 为 (批号, 前缀, 账单数) 元组，每批都有空
前缀总数，其他前缀可能嵌套。输入统计的格式合法。无需完成 LAB-506。

layout 是只能读取一次的乱序流，每项 (批号, start, stop) 表示该批
在左闭右开区间 [start, stop) 的每个键上各有一张账单，其余键为空。
各字段均为整数。出现未知批号、空区间、反向、越界或同批区间重叠
时返回 False。允许区间相邻，也允许不同批次占用相同键。

逐条核对前缀统计，再检查落入所有迁移范围的账单总数是否恰为 target。
全部通过返回 True，否则返回 False。width 可达 128，不能展开区间。
只核验这份分布，不重新求最优值。

提示　类比 Go 中的区间索引。整理每批占用区间后，如何快速回答
“严格小于某个键的账单有几张”？复盘　一个可行样例能否单独证明
不存在迁移量更低的分布？
"""

from collections.abc import Iterable

HOOK = "verify_receipt_layout"
Move = tuple[int, int, int, str, int]
Count = tuple[int, str, int]
Run = tuple[int, int, int]


def solve(width: int, moves: tuple[Move, ...], counts: tuple[Count, ...],
          target: int, layout: Iterable[Run]) -> bool:
    raise NotImplementedError("TODO LAB-507")


def check():
    moves = ((5, 1, 2, "0", 8), (5, 2, 1, "10", 4))
    counts = ((5, "110", 1), (5, "", 11), (5, "0", 6))
    low = ((5, 14, 16), (5, 0, 6), (5, 12, 13), (5, 8, 10))
    assert solve(4, moves, counts, 8, iter(low)) is True
    assert solve(4, moves, counts, 9, iter(low)) is False
    assert solve(4, moves, counts, 10, iter(((5, 8, 13), (5, 2, 8)))) is True
    assert solve(4, moves, counts, 8, iter(((5, 0, 6), (5, 8, 10), (5, 12, 15)))) is False
    assert solve(4, (), ((1, "", 0),), 0, iter(())) is True
    for extra in ((5, 4, 5), (5, 2, 2), (5, 8, 7), (5, -1, 0), (5, 16, 17), (7, 0, 1)):
        assert solve(4, moves, counts, 8, iter((*low, extra))) is False
    assert solve(4, (), ((1, "", 6),), 0, iter(((1, 0, 4), (1, 3, 5)))) is False
    size = 2**128
    assert solve(128, ((1, 2, 3, "1", size // 2),), ((1, "", size), (2, "", 1)),
                 size // 2, iter(((2, 0, 1), (1, 0, size)))) is True
