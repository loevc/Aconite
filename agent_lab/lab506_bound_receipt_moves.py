"""LAB-506 已知几个前缀下的账单数，实际迁移量最少和最多是多少？

同批内每个 width 位二进制键最多存一张账单。moves 是已验证的
迁移计划，每项为 (批号, 源分片, 目标分片, 前缀, 覆盖键数)，
同批前缀互不重叠。统计所有方向合计需要迁移的账单数。

counts 是乱序的 (批号, 前缀, 账单数) 元组，每批都有空前缀总数，
其余前缀可嵌套，父统计已包含子统计。每个前缀只报告一次，计数
为非负整数，前缀合法，所有迁移批次都有统计。未报告的子范围
占用未知。不同批次独立，未迁移批次也要检查统计是否可行。

返回所有符合统计的分布中可达到的 (最少迁移数, 最多迁移数)。
若不存在符合统计的分布，抛 ValueError。width 为正整数，可达 128，
不要枚举全部键，也不要假设账单均匀分布。无需完成 LAB-505。

提示　类比数据库优化器的分层统计。画出每个已知前缀扣除最近一层
已知后代后剩余的键，区分会迁移和留在原地的容量。
复盘　为什么把每条迁移规则各自的最大值相加可能高估总迁移量？
"""

HOOK = "bound_receipt_moves"
Move = tuple[int, int, int, str, int]
Count = tuple[int, str, int]


def solve(width: int, moves: tuple[Move, ...], counts: tuple[Count, ...]) -> tuple[int, int]:
    raise NotImplementedError("TODO LAB-506")


def check():
    moves = ((5, 1, 2, "0", 8), (5, 2, 1, "10", 4))
    counts = ((5, "110", 1), (5, "", 11), (5, "0", 6))
    assert solve(4, (), ()) == (0, 0)
    assert solve(4, (), counts) == (0, 0)
    assert solve(4, moves, counts) == (8, 10)
    assert solve(4, moves, counts + ((5, "11", 2),)) == (9, 9)
    assert solve(4, moves, ((5, "", 5),)) == (1, 5)
    assert solve(4, moves + ((6, 9, 1, "", 16),), counts + ((6, "", 7),)) == (15, 17)
    half = 2**127
    assert solve(128, ((1, 1, 2, "1", half),), ((1, "", half + 1),)) == (1, half)
    for invalid in (((5, "", 17),), ((5, "", 4), (5, "00", 3), (5, "1", 2)),
                    ((5, "", 12), (5, "0", 3)),
                    ((5, "", 7), (5, "1", 4), (5, "10", 3), (5, "11", 0))):
        try:
            solve(4, (), invalid)
        except ValueError:
            continue
        raise AssertionError("即使没有迁移，也要拒绝容量或计数矛盾")
