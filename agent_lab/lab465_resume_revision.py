"""LAB-465 重启后每块从两行改成三行，怎样接着处理未完成的修订？

revision 是待恢复的修订号。applied 按原序记录该修订已经生效的凭证版本，
允许重复。假定每行的效果与记录一起落盘，但整次修订的完成标记尚未写入。
chunks 从该修订第一行重放，每块为 (修订号, 非空版本元组, 是否末块)，
末块后可能还有其他修订。块大小可能改变，修订内的行序必须稳定。

返回惰性迭代器，逐行比对已生效的前缀。核对通过后，按输入块边界
产出 (起始行偏移, 尚未生效的版本元组, 是否末块)。偏移从本修订第 0 行
开始计数。跳过已全部生效的非末块。若连末行也已生效，仍产出
(总行数, (), True)，让调用方只补完成标记。不得读取下一修订。

前缀不符、末块过短、末块之前换修订或输入耗尽时抛出 ValueError。
不能在前缀核对完之前交付新行，发现错误立即停止。若已经交付非末块，
后续中断不能补发完成标记。不得预读下一块，额外空间限一个块。

提示　类比 Go 消费者按日志偏移恢复。在纸上标出每个新块覆盖的行号，
观察已生效前缀在哪个块内结束。按块号跳过可能漏行，按凭证去重也会误删。
复盘　若每行的处理效果和落盘记录分两次提交，重启时还敢直接重放吗？
"""

from collections.abc import Iterator

HOOK = "resume_revision"
Block = tuple[int, tuple[int, ...], bool]


def solve(revision: int, applied: tuple[int, ...], chunks: Iterator[Block]) -> Iterator[Block]:
    raise NotImplementedError("TODO LAB-465")


def check():
    blocks = ((6, (8, 9), False), (6, (9, 7, 8), False), (6, (2,), True))
    source = iter((*blocks, (11, (3,), True)))
    result = solve(6, (8, 9, 9), source)
    assert iter(result) is result
    assert tuple(result) == ((3, (7, 8), False), (5, (2,), True))
    assert next(source) == (11, (3,), True)
    assert tuple(solve(6, (), iter(blocks))) == (
        (0, (8, 9), False), (2, (9, 7, 8), False), (5, (2,), True))
    assert tuple(solve(6, (8, 9, 9, 7, 8, 2), iter(blocks))) == ((6, (), True),)
    assert tuple(solve(6, (8, 9), iter(blocks))) == ((2, (9, 7, 8), False), (5, (2,), True))

    def pause():
        yield blocks[0]
        raise AssertionError("下游暂停时不得预读")

    assert next(solve(6, (8,), pause())) == (1, (9,), False)
    for saved, stream in (
        ((8, 9, 7), blocks), ((8, 9, 1), ((6, (8, 9), True),)),
        ((), ()), ((8, 9), blocks[:1]), ((8, 9), (blocks[0], (7, (1,), True))),
    ):
        try:
            next(solve(6, saved, iter(stream)))
        except ValueError:
            continue
        raise AssertionError("前缀冲突或修订不完整时必须报错")
    partial = solve(6, (), iter(blocks[:1]))
    assert next(partial) == (0, (8, 9), False)
    try:
        next(partial)
    except ValueError:
        return
    raise AssertionError("缺少末块时不能正常结束")
