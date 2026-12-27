"""LAB-151 · 在多个工具之间分配同一笔补包预算。

keys 按调用声明顺序给出唯一的调用 ID。gaps 将每个 ID 映射到 LAB-149
返回的有序、不相交的缺口区间元组或 None。budget 是全批可补的数据包数。
先核对 ID 集合，缺少或多出 ID 均抛 ValueError。只要有调用还没收到末包
或全批缺包数超过预算，返回 None，不允许部分恢复。否则按 keys 顺序返回
(调用 ID, 所需包数) 的元组，略过无需补包的调用。预算非负，区间左闭右开。
不要修改输入，不展开区间。无调用或全部完整返回空元组。
提示　类比 Go 共享资源配额。区间数、缺包数和档案请求次数是三个量。
复盘　如果每个调用独立拿全批预算做预检，哪组输入会让它们同时通过却超支？
"""

HOOK = "repair_plan"
Spans = tuple[tuple[int, int], ...]


def solve(keys: tuple[str, ...], gaps: dict[str, Spans | None],
          budget: int) -> tuple[tuple[str, int], ...] | None:
    raise NotImplementedError("TODO LAB-151")


def check():
    keys = ("z", "m", "a")
    gaps = {"a": ((2, 4),), "m": (), "z": ((0, 1), (5, 8))}
    before = gaps.copy()
    assert solve(keys, gaps, 6) == (("z", 4), ("a", 2))
    assert solve(keys, gaps, 5) is None, "单项都能支付，全批仍超支"
    assert solve(keys, {**gaps, "m": None}, 9) is None
    assert solve(("x",), {"x": ()}, 0) == ()
    assert solve((), {}, 0) == ()
    assert solve(("x",), {"x": ((7, 100_007),)}, 100_001) == (("x", 100_000),)
    assert gaps == before
    for invalid in ({"z": None}, {**gaps, "extra": ()}):
        try:
            solve(keys, invalid, 0)
        except ValueError:
            continue
        raise AssertionError("先核对调用 ID，再判断是否有足够预算")
