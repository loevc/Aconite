"""LAB-606 补读预算有限，怎样让最重要的结论先凑齐核验材料？

pending 是已核验的待补流，按页号严格升序，每项为 (票号, 页号,
受影响的旧行号元组)。每个旧行号只属于一页。claims 按报告顺序
给出 (正整数权重, 所需旧行号元组)。两条流都只能读一次。所需
行号均已核对过，未出现在 pending 中的行已就绪。无需完成 LAB-605。

只做离线规划，假设所选页都能补读成功。每页花费一个名额，
可供多条结论共享。某条结论的全部引用都就绪时才计入其权重，
原本就绪的也计入。依赖相同的不同结论分别计分。材料齐备只
表示可以核验，不能直接断言结论成立。

最多选 budget 页，返回 (最高总分, 所选页号升序元组, 可核验的
结论下标升序元组)。下标从 0 开始。同分先选页数少的方案，
再选页号元组字典序最小的方案。预算非负，页号可达 10**15。

P 个待补页，P<=18，输入总长度 N（含全部行号）。目标时间
O(N+(P+1)*2**P)，空间 O(N+2**P)。提示　类比 Go 的位标志，
先把稀疏页号映射到连续位。按依赖集合汇总权重，再考虑如何
逐位累加所有子集的分数。复盘　为什么单独补任一页都不得分
的两页组合，仍然可能是最优选择？
"""

from collections.abc import Iterable

HOOK = "prioritize_citation_pages"
Missing = tuple[str, int, tuple[int, ...]]
Claim = tuple[int, tuple[int, ...]]


def solve(
    pending: Iterable[Missing], claims: Iterable[Claim], budget: int,
) -> tuple[int, tuple[int, ...], tuple[int, ...]]:
    raise NotImplementedError("TODO LAB-606")


def check():
    pages = (("a", 1, (0, 3)), ("a", 4, (1,)), ("b", 8, (2,)))
    claims = ((6, (0, 3)), (10, (1, 2)), (2, (4,)), (3, (1, 2, 4)))

    def run(items, budget, expected, missing=pages):
        assert solve(iter(missing), iter(items), budget) == expected

    run((), 3, (0, (), ()))
    run(claims, 0, (2, (), (2,)))
    run(claims, 1, (8, (1,), (0, 2)))
    run(claims, 2, (15, (4, 8), (1, 2, 3)))
    run(claims, 9, (21, (1, 4, 8), (0, 1, 2, 3)))
    run(claims, 0, (21, (), (0, 1, 2, 3)), ())
    run(((5, (0, 1)), (5, (2,))), 2, (5, (8,), (1,)))
    run(((5, (1, 2)), (5, (0, 2))), 2, (5, (1, 8), (1,)))
    n = 10**15
    run(((1, (3,)),), 2, (1, (n,), (0,)), (("z", n, (3,)),))
