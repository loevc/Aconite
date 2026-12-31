"""LAB-603 Agent 已生成分页计划，运行时能直接发出第一批请求吗？

mapping 是已核验的 (旧行号, 新行号) 一次性流。新行号互异，
可能乱序，每页 size 行，行号和页号从 0 起。blocked 是执行时
的禁读页号流，可能乱序或重复。两者都属于本轮固定快照。
plan 为 None 或 (声称的总页数, 请求元组)，每个请求是整数
闭区间 (首页, 尾页)。字段类型可信，计划内容待核验。

必须在首次调用 fetch 前核验整个计划。最多 limit 个请求，每次
读取 1 到 width 页，各段非负、升序且互不重叠。总页数必须
与声明一致且不超过 page_budget。每个新行号所在页都要覆盖，
每段首尾页都必须有引用，段内不得包含任何禁读页。允许夹带
未禁读的中间页，无需证明全局最优。空引用只接受 (0, ())。

缺少计划或任一条件不满足时抛 ValueError，不能发出任何请求。
通过后按顺序对每段调用一次内存模拟器 fetch(首页, 尾页)，
按原顺序返回票号字符串元组。回调异常原样传播，立刻停止，
不重试。无需完成 LAB-602，禁止外部访问。

size、width 为正，预算非负。页号可达 10**15。输入共 N 项，
除回调外时间 O(N log(N+1))，空间 O(N)，不能按跨度展开页面。
提示　类比 Go 服务在发送批量请求前做权限校验。考虑将禁读页
排序后查找每段的第一个潜在冲突。复盘　若最后一段违规，
为什么边检查边读取会留下无法撤销的访问记录？
"""

from collections.abc import Callable, Iterable

HOOK = "dispatch_citation_pages"
Pair = tuple[int, int]
Plan = tuple[int, tuple[Pair, ...]]


def solve(
    mapping: Iterable[Pair], size: int, width: int, limit: int, page_budget: int,
    blocked: Iterable[int], plan: Plan | None, fetch: Callable[[int, int], str],
) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-603")


def check():
    rows = ((0, 8), (1, 0), (2, 4), (3, 5))
    plan = (4, ((0, 0), (2, 4)))
    calls = []

    def run(proposal, denied=(), data=rows, width=3, limit=2, budget=4, error=None):
        calls.clear()

        def fetch(lo, hi):
            calls.append((lo, hi))
            if error:
                raise error
            return f"ticket-{lo}"

        return solve(iter(data), 2, width, limit, budget, iter(denied), proposal, fetch)

    assert run(plan, (9, 1, 1)) == ("ticket-0", "ticket-2")
    assert calls == [(0, 0), (2, 4)]
    assert run((0, ()), data=()) == () and not calls
    n = 10**15
    assert run((n+1, ((0, n),)), data=((0, 0), (1, 2*n)), width=n+1, budget=n+1) == ("ticket-0",)

    def reject(*args, **kwargs):
        try:
            run(*args, **kwargs)
        except ValueError:
            assert not calls
            return
        raise AssertionError("无效计划必须在首次读取前拒绝")

    reject(None)
    reject(plan, (10, 3, 3))
    reject(plan, width=2)
    reject(plan, limit=1)
    reject(plan, budget=3)
    reject((3, plan[1]))
    reject((2, ((0, 0), (4, 4))))
    reject((4, ((2, 4), (0, 0))))
    reject((4, ((0, 1), (2, 3))), data=((0, 0), (1, 4), (2, 6)))
    reject((6, ((0, 2), (2, 4))), budget=6)
    error = TimeoutError("读取超时")
    try:
        run(plan, error=error)
    except TimeoutError as exc:
        assert exc is error and calls == [(0, 0)]
    else:
        raise AssertionError("不得吞掉读取异常")
