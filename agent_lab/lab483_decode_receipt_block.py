"""LAB-483 归档与内存的交界回执一致，整块数据就一定完整吗？

为 LAB-482 的归档回调解码一个二进制块。可信清单给出块首版本
base、记录数 count 和整块的 zlib.crc32 校验值 checksum。块无头部，
每条记录按 context_checkpoint.RECEIPT_RECORD 的大端格式存储，
依次是版本、任务编号、状态码、累计费用。状态码 0、1、2 分别代表
running、done、cancelled。任务编号和费用允许为 0。版本必须从 base
连续递增。不同任务的回执可以交错，状态转换留给下游检查。

请求保证 base <= first <= last < base + count。返回闭区间 [first, last]
内的 (版本, (任务编号, 状态名, 累计费用)) 元组。返回前必须验证整个块，
包括请求范围之外的行。长度不符（含尾部多余字节）、校验值不符、
版本错位或未知状态码均抛出 ValueError，不能返回部分数据。

只保留请求的记录，避免复制整块。无需完成 LAB-482。
提示　类比 Java ByteBuffer 读取定长记录。查看 Struct.size 和
iter_unpack，先想想如何避免截断输入引发底层解包异常。
复盘　CRC 用来发现意外损坏。若清单也可以被替换，校验通过还能说明什么？
"""

import zlib

from .context_checkpoint import RECEIPT_RECORD

HOOK = "decode_receipt_block"
Entry = tuple[int, tuple[int, str, int]]


def solve(block: bytes, base: int, count: int, checksum: int,
          first: int, last: int) -> tuple[Entry, ...]:
    raise NotImplementedError("TODO LAB-483")


def check():
    pack = RECEIPT_RECORD.pack
    n = 2**63 + 1
    a = pack(n, 0, 0, 0)
    b = pack(n + 1, 5, 1, n)
    c = pack(n + 2, 0, 2, 3)
    block = a + b + c
    crc = zlib.crc32(block)
    expected = ((n, (0, "running", 0)), (n + 1, (5, "done", n)), (n + 2, (0, "cancelled", 3)))
    assert solve(block, n, 3, crc, n, n + 2) == expected
    assert solve(block, n, 3, crc, n + 1, n + 1) == expected[1:2]
    assert solve(c, n + 2, 1, zlib.crc32(c), n + 2, n + 2) == expected[2:]
    for bad, checksum in (
        (pack(n, 0, 0, 1) + b + c, crc),
        (block[:-1], zlib.crc32(block[:-1])),
        (block + c, zlib.crc32(block + c)),
        (a + b + b, zlib.crc32(a + b + b)),
        (a + b + pack(n + 2, 0, 9, 3), zlib.crc32(a + b + pack(n + 2, 0, 9, 3))),
    ):
        try:
            solve(bad, n, 3, checksum, n + 1, n + 1)
        except ValueError:
            continue
        raise AssertionError("即使只取中间一行，也必须验证整个归档块")
