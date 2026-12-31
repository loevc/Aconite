"""LAB-604 收到的分页回执数量够了，能断言所有证据都到了吗？

spans 是已通过预检的请求元组，每项 (首页, 尾页) 是非负闭区间，
按首页升序、互不重叠。tickets 应按相同顺序为每段提供一个
非空且唯一的票号。先检查数量、空串和重复，失败抛 ValueError，
不得消费回执。snapshot 是固定的导出快照名。无需完成 LAB-603。

receipts 是一次性流，每项 (票号, 快照名, 页号, 页面引用)。
引用为非空字符串，只代表本地已缓存页面，不含页面内容。允许
乱序和完全相同的重复投递。未知票号、快照不符、页号超出票号
绑定范围、空引用或同页引用冲突都抛 ValueError。必须检查尾部，
不能在收齐时提前返回。不同页可共用同一引用。

返回 (已收, 缺口)。已收为按页号升序的 (页号, 引用) 元组组成
的元组。缺口为按首页升序的 (票号, 首页, 尾页) 元组组成的元组，
每段是同一票号内最大连续缺页闭区间，相邻票号不能合并。
仅整理回执，不发起补读。页号可达 10**15，禁止逐页展开请求。

R 个请求、M 条回执，目标时间 O(R+M log(M+1))，空间 O(R+M)。
提示　类比 Java 消费者按业务键去重。先定位票号绑定的范围，
再考虑已收页号之间以及两端的空隙。复盘　为何快照校验必须
覆盖重复投递的回执？
"""

from collections.abc import Iterable

HOOK = "collect_citation_pages"
Pair = tuple[int, int]
Receipt = tuple[str, str, int, str]


def solve(
    spans: tuple[Pair, ...], tickets: tuple[str, ...], snapshot: str, receipts: Iterable[Receipt],
) -> tuple[tuple[tuple[int, str], ...], tuple[tuple[str, int, int], ...]]:
    raise NotImplementedError("TODO LAB-604")


def check():
    spans = ((0, 2), (3, 5))
    tickets = ("a", "b")
    rows = tuple(("a" if i < 3 else "b", "s", i, f"p{i}") for i in range(6))

    def run(events):
        return solve(spans, tickets, "s", iter(events))

    assert solve((), (), "s", iter(())) == ((), ())
    assert run(()) == ((), (("a", 0, 2), ("b", 3, 5)))
    assert run((rows[4], rows[1], rows[4])) == (
        ((1, "p1"), (4, "p4")), (("a", 0, 0), ("a", 2, 2), ("b", 3, 3), ("b", 5, 5)))
    assert run((*reversed(rows), rows[0])) == (tuple((i, f"p{i}") for i in range(6)), ())
    n = 10**15
    assert solve(((0, n),), ("a",), "s", iter((rows[0], ("a", "s", n, "p0")))) == (
        ((0, "p0"), (n, "p0")), (("a", 1, n - 1),))

    for bad in (("x", "s", 0, "p0"), ("b", "s", 0, "p0"), ("a", "old", 0, "p0"),
                ("a", "s", 0, "other"), ("a", "s", -1, "p0"), ("b", "s", 6, "p6")):
        try:
            run((*rows, bad))
        except ValueError:
            continue
        raise AssertionError("不能忽略末尾的违规回执")

    try:
        run((("a", "s", 0, ""),))
    except ValueError:
        pass
    else:
        raise AssertionError("空引用不能算已收")

    def forbidden():
        raise AssertionError("票号未通过检查就读取了回执")
        yield

    for invalid in (("a",), ("a", "a"), ("a", ""), ("a", "b", "c")):
        try:
            solve(spans, invalid, "s", forbidden())
        except ValueError:
            continue
        raise AssertionError("应拒绝无效票号列表")
