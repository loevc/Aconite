"""LAB-553 两条证据都能单独跳过，Agent 能同时答应吗？

left、right 将两侧全局唯一的非负证据编号映射到正整数复查费。
pairs 列出全部互异的 (左编号, 右编号) 矛盾对，每对至少复查一个
端点，同一编号只付费一次。shares 按顺序给出非负整数份额，每个
编号承担的总份额不超过费用，所有份额之和已等于原最低费用。

review 中的编号必须复查，keep 中的编号必须保留原证据、跳过复查。
两者只含已知编号，可能重叠。若无法同时满足要求并保持原最低费用，
返回 None，即使加钱可行也不能替用户提高预算。否则返回复查编号
的 frozenset。同价时要求选中的右侧集合包含于其他所有满足条件的
最低费用方案的右侧集合。单练无需完成前题。

不得修改输入、重跑最大流或枚举方案。时间和空间均为 O(编号数 +
矛盾对数)。提示　类比 Java 服务中配置项的依赖传播。先把两侧的
复查与保留要求翻译成割两边的位置约束，再考虑残量图的可达性。
零份额也要覆盖，正份额可以撤回。复盘　为什么只检查 keep 内有
没有直接矛盾，还无法判断预算是否足够？
"""

HOOK = "constrain_peak_plan"


def solve(
    left: dict[int, int], right: dict[int, int],
    pairs: tuple[tuple[int, int], ...], shares: tuple[int, ...],
    review: frozenset[int], keep: frozenset[int],
) -> frozenset[int] | None:
    raise NotImplementedError("TODO LAB-553")


def check():
    def run(args, review, keep, expected):
        before = args[0].copy(), args[1].copy()
        result = solve(*args, frozenset(review), frozenset(keep))
        assert args[:2] == before
        if expected is None:
            assert result is None
        else:
            assert isinstance(result, frozenset) and result == frozenset(expected)

    run(({}, {}, (), ()), (), (), ())
    run(({0: 1}, {}, (), ()), (0,), (), None)
    chain = ({1: 1, 2: 1, 3: 1}, {4: 1, 5: 1, 6: 1},
             ((1, 4), (1, 5), (2, 5), (2, 6), (3, 6)), (1, 0, 1, 0, 1))
    run(chain, (), (), (1, 2, 3))
    run(chain, (2,), (2,), None)
    run(chain, (), (1,), (4, 5, 6))
    run(chain, (), (6,), (1, 2, 3))
    run(chain, (), (1, 6), None)
    run(chain, (), (3, 4), (1, 2, 6))
    run(chain, (5,), (4,), (1, 5, 6))
    run(chain, (3, 4), (), None)
    weighted = ({8: 4}, {9: 2}, ((8, 9),), (2,))
    run(weighted, (), (), (9,))
    run(weighted, (8,), (), None)
    run(weighted, (), (9,), None)
