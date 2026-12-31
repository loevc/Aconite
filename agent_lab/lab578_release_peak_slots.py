"""LAB-578 逐条切换时，临时名额最早在哪一步可以永久归还？

batches 按时刻严格递增，每项为 (批次时刻, 常规容量, 初始占用,
已借名额)。时刻、占用和借用数均为非负整数，常规容量为正整数，
初始占用不超过常规容量。moves 是一次性切换顺序流，每项为
(原批次时刻或 None, 目标批次时刻)。两端不同且批次已知，None
表示新加入。每步先占用目标名额再释放原名额。无需完成前题。

预演期间以全部借用量检查顺序。若目标无空位或原批次没有占用，
立即抛出 ValueError(从 1 开始的步骤号)，不得继续读取。输入异常
原样传播。保证顺序合法时，最终每批占用都回到常规容量以内。

返回按 (步骤号, 批次时刻) 升序的 (步骤号, 批次时刻, 归还数量)
元组序列，外层也为元组。步骤 0 表示开始前，其他表示完成该步后。
每个时刻都尽早归还所有后续不再需要的名额，同批同一步合并，
只列正数。已归还不能再借。仅预演，不实际归还。

批次数与步骤数之和为 N，时间 O(N log(N+1))，空间 O(N)。名额可达
10**15，不能逐名额展开。提示　类比 Go 服务按资源记录用量变化，
考虑未来占用峰值，区分暂时空闲与永久空闲。复盘　为何不能只看
第一轮交换结束时的占用量？
"""

from collections.abc import Iterable

HOOK = "release_peak_slots"
Batch = tuple[int, int, int, int]
Move = tuple[int | None, int]


def solve(
    batches: tuple[Batch, ...], moves: Iterable[Move],
) -> tuple[tuple[int, int, int], ...]:
    raise NotImplementedError("TODO LAB-578")


def check():
    assert solve((), iter(())) == ()
    assert solve(((0, 1, 0, 10**15),), iter(())) == ((0, 0, 10**15),)
    slots = ((0, 1, 1, 3), (4, 2, 2, 0), (8, 1, 1, 2))
    moves = ((4, 0), (0, 4), (8, 0), (4, 0), (0, 8), (0, 4))
    assert solve(slots, iter(moves)) == ((0, 0, 1), (0, 8, 2), (5, 0, 1), (6, 0, 1))
    pairs = ((0, 1, 1, 1), (4, 1, 1, 1))
    assert solve(pairs, iter(((4, 0), (0, 4)) * 2)) == ((0, 4, 1), (4, 0, 1))
    assert solve(pairs, iter(((4, 0), (0, 4), (0, 4), (4, 0)))) == ((2, 0, 1), (4, 4, 1))
    assert solve(((0, 1, 0, 1),), iter(((None, 0),))) == ((0, 0, 1),)

    def reject(rows, step, initial=pairs):
        def source():
            yield from rows
            raise AssertionError("不得越过非法步骤")

        try:
            solve(initial, source())
        except ValueError as exc:
            assert exc.args == (step,)
        else:
            raise AssertionError("未拒绝非法切换")

    reject(((None, 0), (4, 0)), 2)
    reject(((4, 0), (4, 0)), 2, ((0, 2, 0, 0), (4, 1, 1, 0)))
    error = OSError("读取中断")

    def broken():
        yield 4, 0
        raise error

    try:
        solve(pairs, broken())
    except OSError as exc:
        assert exc is error
    else:
        raise AssertionError("读取失败不能提前归还")
