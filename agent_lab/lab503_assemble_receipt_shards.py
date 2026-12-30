"""LAB-503 分片账单里，已收到的金额合计为零就能报告零贡献吗？

为 LAB-502 的一次补查组装响应。version 是目标版本，required 是按
请求顺序建立的字典，键为批号，值为该批必须覆盖的非空分片集合。
packets 是只能读取一次的乱序流，每条为 (版本, 批号, 分片号, 净贡献)。
每条记录是该分片的完整结果，贡献为有符号整数，允许零。

先忽略异版记录。同版记录若超出批号或对应分片范围，抛 ValueError。
同批同分片重投相同金额只算一次，金额冲突则抛 ValueError。即使所有
批次已齐也要检查后续记录。不同批次可使用相同的分片号。

只汇总所有必需分片都已到齐的批次，返回 (目标版本, 已完成批号元组,
非零明细元组)。明细为 (批号, 全部分片净贡献之和)。两处均按请求
顺序排列。合计为零的完整批次只出现在已完成列表，缺片批次两处
都不出现。不要修改 required，无需完成 LAB-502。

提示　类比 Go 中按分区收集多个 worker 的结果。把覆盖情况与金额
分开记录。复盘　若只用收到的包数判断完成，重投会造成什么误判？
"""

from collections.abc import Iterable

HOOK = "assemble_receipt_shards"
Packet = tuple[int, int, int, int]


def solve(version: int, required: dict[int, frozenset[int]], packets: Iterable[Packet]
          ) -> tuple[int, tuple[int, ...], tuple[tuple[int, int], ...]]:
    raise NotImplementedError("TODO LAB-503")


def check():
    need = {5: frozenset({0, 1}), 2: frozenset({0}), 7: frozenset({1, 2}),
            3: frozenset({0, 2}), 6: frozenset({0})}
    original = tuple(need.items())
    packets = ((8, 3, 2, 4), (8, 2, 0, -2), (7, 9, 9, 1), (8, 5, 1, 3),
               (8, 7, 1, 6), (8, 7, 1, 6), (7, 7, 2, -6), (8, 3, 0, -4),
               (8, 5, 0, 2), (8, 6, 0, 0), (8, 5, 1, 3))
    expected = (8, (5, 2, 3, 6), ((5, 5), (2, -2)))
    assert solve(8, need, iter(packets)) == expected
    assert solve(8, need, reversed(packets)) == expected
    assert tuple(need.items()) == original
    assert solve(8, need, iter(())) == (8, (), ())
    assert solve(8, {}, iter(())) == (8, (), ())
    complete = packets + ((8, 7, 2, -6),)
    for extra in ((8, 7, 1, 0), (8, 6, 0, 1), (8, 2, 1, 0), (8, 9, 0, 1)):
        try:
            solve(8, need, iter(complete + (extra,)))
        except ValueError:
            continue
        raise AssertionError("已齐批次仍应检查迟到的冲突或越界分片")
