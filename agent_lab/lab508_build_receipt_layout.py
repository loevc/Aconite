"""LAB-508 迁移量在上下界之间，能给出一份可复核的账单分布吗？

每批每个 width 位无符号整数键最多一张账单。moves 中每项为
(批号, 源分片, 目标分片, 二进制前缀, 覆盖键数)，同批迁移范围
互不重叠。counts 是乱序的 (批号, 前缀, 账单数) 元组，每批都有
空前缀总数，父统计包含子统计。两份输入格式合法，统计可能矛盾。

构造满足全部统计且跨批迁移总数恰为 target 的分布。无解返回 None。
多解时，把每份分布的所有 (批号, 占用键) 升序排列，取该序列字典序
最小的一份。再把同批连续占用键合并成最大的左闭右开区间，按批号、
起点升序返回 (批号, start, stop) 元组序列。全空的可行分布返回 ()。
只生成模拟样例，不执行迁移。无需完成 LAB-506 或 LAB-507。

width 可达 128，不要逐键或逐张枚举。提示　类比 Go 分段分配器，
按前缀边界切出属性一致的区间。优先填小键时，要给剩余统计和
迁移目标留下足够容量。复盘　为什么先给第一批分配最多迁移量，
未必能得到字典序最小的分布？
"""

HOOK = "build_receipt_layout"
Move = tuple[int, int, int, str, int]
Count = tuple[int, str, int]
Run = tuple[int, int, int]


def solve(width: int, moves: tuple[Move, ...], counts: tuple[Count, ...],
          target: int) -> tuple[Run, ...] | None:
    raise NotImplementedError("TODO LAB-508")


def check():
    moves = ((5, 1, 2, "0", 8), (5, 2, 1, "10", 4))
    counts = ((5, "110", 1), (5, "", 11), (5, "0", 6))
    assert solve(4, moves, counts, 7) is None
    assert solve(4, moves, counts, 11) is None
    assert solve(4, moves, counts, 9) == ((5, 0, 6), (5, 8, 11), (5, 12, 13), (5, 14, 15))
    assert solve(4, moves, counts, 10) == ((5, 0, 6), (5, 8, 13))
    assert solve(2, (), ((1, "", 0),), 0) == ()
    assert solve(2, (), ((1, "", 3), (1, "0", 0)), 0) is None
    both = ((1, 1, 2, "1", 2), (2, 1, 2, "1", 2))
    assert solve(2, both, ((2, "", 1), (1, "", 1)), 1) == ((1, 0, 1), (2, 2, 3))
    half = 2**127
    assert solve(128, ((1, 1, 2, "1", half),), ((1, "", half),), 1) == (
        (1, 0, half - 1), (1, half, half + 1))
