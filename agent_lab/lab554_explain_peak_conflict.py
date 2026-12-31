"""LAB-554 原预算内无法满足要求，Agent 能指出最短的冲突链吗？

left、right 将两侧全局唯一的非负证据编号映射到正整数复查费。
pairs 是全部互异的 (左编号, 右编号) 矛盾对，每对至少复查一个
端点，各编号只付费一次。shares 依次给出非负整数份额，每个编号
承担的总份额不超其费用，份额总和已等于原最低费用。review 要求
复查，keep 要求跳过，两者只含已知编号，允许重叠。无需完成前题。

用“左侧跳过、右侧复查”表示链上编号的状态。链的起点必须处于
该状态，终点被迫处于相反状态。强制状态有两个来源：用户要求，
以及尚有费用余额的编号在原最低费用下只能跳过。任意矛盾对允许
从左走到右，只有正份额对允许从右走到左（原预算下不能两端都付）。

返回编号元组，优先选编号个数最少的冲突链，同长选字典序最小的。
同一编号同时被强制为相反状态时可形成单点链。要求可满足时返回
None。不得修改输入。允许对邻接表排序，额外空间须为 O(点数+边数)。

提示　类比 Go 中多源 BFS 的前驱表，避免为每个队列元素复制整条路径。
复盘　输入顺序变化时，报告如何保持一致？换一组最优份额又会怎样？
"""

HOOK = "explain_peak_conflict"


def solve(
    left: dict[int, int], right: dict[int, int],
    pairs: tuple[tuple[int, int], ...], shares: tuple[int, ...],
    review: frozenset[int], keep: frozenset[int],
) -> tuple[int, ...] | None:
    raise NotImplementedError("TODO LAB-554")


def check():
    def run(args, review, keep, expected):
        before = args[0].copy(), args[1].copy()
        assert solve(*args, frozenset(review), frozenset(keep)) == expected
        assert args[:2] == before

    run(({}, {}, (), ()), (), (), None)
    run(({0: 2}, {9: 1}, (), ()), (9, 0), (), (0,))
    run(({8: 4}, {9: 2}, ((8, 9),), (2,)), (), (9,), (8, 9))
    run(({8: 2}, {9: 4}, ((8, 9),), (2,)), (), (8,), (8, 9))
    pairs = ((1, 6), (3, 6), (3, 7), (1, 5), (2, 5), (2, 7), (1, 4), (8, 7))
    shares = (0, 1, 0, 0, 1, 0, 1, 1)
    args = ({1: 1, 2: 1, 3: 1, 8: 1}, {4: 1, 5: 1, 6: 1, 7: 1}, pairs, shares)
    run(args, (), (1, 7), (1, 5, 2, 7))
    run((*args[:2], pairs[::-1], shares[::-1]), (), (1, 7), (1, 5, 2, 7))
    run(args, (), (1, 8, 7), (8, 7))
    run(args, (7,), (1, 7), (7,))
    run(args, (5, 2), (), (5, 2))
    run(args, (5, 1), (), None)
    run(args, (), (4, 8), None)
