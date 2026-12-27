"""LAB-246 两组乱序评测记录能否逐条比较？

每个 Trial 是合法记录。ticket 为工单号，replay 为工单内回放编号，snapshot 标识
完全相同的输入（含预录修订序列）。published 表示发布了通过核验的引用，False 表示
使用保底答复。requests 是额外请求模型的次数。每侧内部按 (ticket, replay) 去重，
完全相同的重复行折叠，同键不同记录抛 ValueError。两侧去重后必须键集完全相同，
且每对 snapshot 一致，否则抛 ValueError。返回 (基线, 候选) 对的元组，按基线首次
出现顺序排列。两侧都空时返回空元组。输入只读，期望线性时间。

提示：类比 Java Map 的复合主键，先考虑重复投递，再考虑关联另一张表。
复盘：直接对两组记录 zip 或只取交集，分别会掩盖什么问题？
"""

from dataclasses import replace

from .repair_bench import BASE, NEXT, Pair, Trial

HOOK = "pair_trials"


def solve(baseline: tuple[Trial, ...], candidate: tuple[Trial, ...]) -> tuple[Pair, ...]:
    raise NotImplementedError("TODO LAB-246")


def check():
    assert solve((), ()) == ()
    expected = ((BASE[0], NEXT[2]), (BASE[1], NEXT[3]), (BASE[2], NEXT[1]), (BASE[3], NEXT[0]))
    assert solve(BASE, NEXT) == expected
    assert solve(BASE + BASE[:2], NEXT[::-1] + NEXT) == expected
    for left, right in ((BASE, NEXT[1:]), (BASE[1:], NEXT), (BASE, NEXT + (BASE[1],)),
                        (BASE + (NEXT[1],), NEXT), (BASE, (replace(NEXT[0], snapshot="changed"), *NEXT[1:]))):
        try:
            solve(left, right)
        except ValueError:
            continue
        raise AssertionError("不能比较不完整、冲突或输入不同的回放")
