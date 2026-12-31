"""LAB-610 自己的材料已齐，为什么诊断结论仍会失去核验依据？

报告中每条结论必须同时具备自身材料和全部前置结论的核验依据。
claims 是一次性流，按报告顺序给出 (自身最小故障组合, 前置编号元组)。
编号从 0 开始，可向后引用。前置编号合法且组内不重复。故障组合
沿用 LAB-609 的约定，升序票号元组表示这些票同时失效能阻断自身
核验，已取最短且字典序最小。() 表示原本就缺材料，None 表示
自身材料不受票号影响。各条结论共用同一批票号。无需完成前题。

按报告顺序返回元组。每项从自己和全部直接、间接前置中选择
能阻断本条核验的 (故障组合, 来源编号)，依次优先票数少、组合
字典序小、原始来源编号小。没有任何阻断方式时该项为 None。
任意位置有循环依赖都抛 ValueError，包括自引用，避免循环论证。
这里只检查依据是否齐备，不判断诊断内容是否正确。

V 条结论，E 条依赖，每个故障组合最多 K 张票。目标时间
O((V+E+1)·(K+1))，避免深递归和逐条展开全部祖先。
提示　类比 Go 构建任务的依赖调度。哪些任务已能确定结果？
沿依赖边传递反例时，注意保留最初的来源编号。
复盘　共享前置时，为什么无需把两条路径的故障组合求并集？
"""

from collections.abc import Iterable

HOOK = "propagate_claim_cuts"
Cut = tuple[str, ...]
Claim = tuple[Cut | None, tuple[int, ...]]


def solve(claims: Iterable[Claim]) -> tuple[tuple[Cut, int] | None, ...]:
    raise NotImplementedError("TODO LAB-610")


def check():
    a, b, ab = ("a",), ("b",), ("a", "b")
    assert solve(iter(())) == ()
    assert solve(iter(((None, ()), (None, (0,)), ((), (1,))))) == (None, None, ((), 2))
    diamond = ((ab, (2, 1)), (None, (3,)), (b, (3,)), (a, ()))
    assert solve(iter(diamond)) == ((a, 3),) * 4
    ties = ((None, (3, 2, 1)), (b, ()), (b, ()), (ab, ()), ((), (0,)))
    assert solve(iter(ties)) == ((b, 1), (b, 1), (b, 2), (ab, 3), ((), 4))
    assert solve(iter(((None, (1,)), (a, (2,)), ((), ())))) == (((), 2),) * 3
    for cycle in (((None, (0,)),), (((), ()), (a, (2,)), (None, (1, 0)))):
        try:
            solve(iter(cycle))
        except ValueError:
            continue
        raise AssertionError("循环依赖必须拒绝")
    chain = ((None, (i + 1,)) if i < 2000 else (ab, ()) for i in range(2001))
    assert solve(chain) == ((ab, 2000),) * 2001
