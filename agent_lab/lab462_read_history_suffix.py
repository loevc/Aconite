"""LAB-462 翻页时旧日志被清理，哪些历史还能交给裁决复核？

本轮固定 0 <= start <= head。第一次调用 read(start, head)，此后用
上页的 end 作为 cursor，始终传入原来的 head。到达 head 立即停止。
read(cursor, head) 原子返回 (floor, end, rows)。floor 是此刻已清理到的
修订号，单调不减，可能超过 head。end 是扫描覆盖到的修订号。
rows 是 (修订号, 凭证版本) 的元组，完整覆盖 max(cursor, floor) 到 end
的左开右闭区间，允许空页、乱序和重复。空页也能证明区间内没有变更。

返回 (下界, 记录元组)，表示 (start, head] 内能证明完整且以 head 结束的
最长连续区间。保留页序和页内原序。已读记录不受后续清理影响，但若
未读部分被清理，缺口之前的记录全部舍弃。否则 LAB-461 可能误判 keep。
若 floor >= head，立即返回 (head, ())。其余情况下若 end 没有超过
max(cursor, floor) 或越过 head，立即抛出 ValueError，避免死循环或混入新数据。
不重读，不按修订号逐个遍历。只需在内存中缓存当前连续段。

提示　类比 Go 消费者的已读偏移量。把已扫描区间涂色，观察清理位置
恰好落在游标和越过游标有何区别。
复盘　如果只保存最后一页的 floor，为什么有时会让用户多审一遍？
"""

from collections.abc import Callable

HOOK = "read_history_suffix"
Rows = tuple[tuple[int, int], ...]


def solve(start: int, head: int,
          read: Callable[[int, int], tuple[int, int, Rows]]) -> tuple[int, Rows]:
    raise NotImplementedError("TODO LAB-462")


def check():
    def run(start, head, pages):
        pending = iter(pages)

        def read(cursor, ceiling):
            page = next(pending, None)
            assert page is not None and (cursor, ceiling) == (page[0], head)
            return page[1:]

        result = solve(start, head, read)
        assert next(pending, None) is None
        return result

    n = 10**15
    assert run(5, 5, []) == (5, ())
    assert run(2, n, [
        (2, 0, 6, ((5, 4), (3, 8))),
        (6, 6, 9, ()),
        (9, 7, n, ((n, 1), (n, 1))),
    ]) == (2, ((5, 4), (3, 8), (n, 1), (n, 1)))
    assert run(0, 20, [
        (0, 2, 5, ((4, 8),)),
        (5, 7, 9, ((8, 9),)),
        (9, 12, 17, ((13, 1),)),
        (17, 17, 20, ()),
    ]) == (12, ((13, 1),))
    assert run(1, 9, [(1, 4, 9, ())]) == (4, ())
    for floor in (9, 12):
        assert run(1, 9, [(1, 0, 3, ((3, 1),)), (3, floor, 9, ())]) == (9, ())
    for floor, end in ((0, 3), (0, 2), (5, 5), (1, 10)):
        try:
            run(3, 9, [(3, floor, end, ())])
        except ValueError:
            continue
        raise AssertionError("无进展或越界时应停止并报错")
