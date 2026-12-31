"""LAB-561 如何缩小重复试算的日志，同时保留每一次逻辑查询？

同一版本内，(复查集合, 保留集合) 唯一决定冲突链，None 表示
可行。history 是已展开的记录元组，每条为 (复查集合, 保留集合,
冲突链或 None)。返回可接入日志追加器的 write(index, record)。
单练无需完成前题。

位置从零开始。首次出现的查询写完整记录，重复查询只写第一次出现
的绝对位置（整数，可能为 0）。每条都调用一次 append(index, payload)，
不能跳过重复项或引用上一次重复项。构造时只扫描旧历史，不写入。
同一查询结果不一致时抛出 TrialDrift，旧历史在构造时检查，新记录
在写入前检查。先检查位置，若非下一位置则抛出 ValueError。

append 同步原子追加，抛出异常表示确定未写入。原样传播，不自动
重试。只有成功后才能推进位置和更新索引。拒绝或失败后仍可在原
位置继续。不得修改输入。除底层日志外，只保留与不同查询数成正比
的索引，每次追加平均时间 O(1)，忽略键值比较与哈希成本。

提示　类比 Java 中为重复对象分配编号的序列化器。复盘　如果以
完整记录为键，两个相同请求的结果不一致时会漏掉什么？
"""

from collections.abc import Callable

HOOK = "intern_peak_trials"
Record = tuple[frozenset[int], frozenset[int], tuple[int, ...] | None]


class TrialDrift(ValueError):
    """同一版本内查询结果发生变化。"""


def solve(
    history: tuple[Record, ...], append: Callable[[int, Record | int], None],
) -> Callable[[int, Record], None]:
    raise NotImplementedError("TODO LAB-561")


def check():
    x, y = frozenset({1}), frozenset({2})
    a, b, c = (x, y, None), (y, x, None), (x, x, (1,))
    changed = (x, y, (1, 2))
    writes = []

    def append(i, value):
        assert type(value) in (int, tuple)
        writes.append((i, value))

    def reject(action, kind):
        try:
            action()
        except kind:
            return
        raise AssertionError("未拒绝日志冲突")

    reject(lambda: solve((a, b, changed), append), TrialDrift)
    write = solve((a, b, a), append)
    reject(lambda: write(2, a), ValueError)
    reject(lambda: write(4, b), ValueError)
    reject(lambda: write(3, changed), TrialDrift)
    assert not writes
    for index, entry in enumerate((a, b, c, c, c), 3):
        write(index, entry)
    assert writes == [(3, 0), (4, 1), (5, c), (6, 5), (7, 5)]
    reject(lambda: write(8, (x, x, None)), TrialDrift)
    write(8, a)
    assert writes[-1] == (8, 0) and len(writes) == 6

    error = OSError("追加未提交")
    attempts = []

    def flaky(index, value):
        attempts.append((index, value))
        if len(attempts) in (1, 3):
            raise error

    write = solve((), flaky)
    for i, entry in ((0, a), (1, changed)):
        try:
            write(i, entry)
        except OSError as exc:
            assert exc is error
        else:
            raise AssertionError("写入异常必须传播")
        write(i, changed)
    assert attempts == [(0, a), (0, changed), (1, 0), (1, 0)]
