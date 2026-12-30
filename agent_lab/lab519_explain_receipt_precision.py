"""LAB-519 没有一档精度能保持全部判断，最少引用哪些规则就能解释？

limit 在 0 至 6 之间，允许的小数位数为 0 至 limit（含）。failures
是只能读取一次的记录流。每项 (规则编号, 失真档位集合) 说明该规则
在哪些小数位数下与精确判断不一致。规则编号为互异非负整数，输入
乱序。集合可为空，若含范围外档位则抛 ValueError，不能提前漏检。

选择尽量少的规则，使每档至少被一条所选规则排除。按编号升序返回
所选编号元组。若有多个同样短的解释，返回字典序最小的元组。
若仍存在不失真的档位则返回 None。只解释失败，不修改或放宽规则。
无需完成 LAB-518。

规则可能有数万条，不要枚举规则子集。提示　类比 Go 中的权限位集，
用一个整数表示已经排除的档位。若两组证据覆盖相同档位，后续还
需要同时保留它们吗？复盘　为什么优先挑覆盖档位最多的规则可能
得到更长的解释？
"""

from collections.abc import Iterable

HOOK = "explain_receipt_precision"
Failure = tuple[int, frozenset[int]]


def solve(limit: int, failures: Iterable[Failure]) -> tuple[int, ...] | None:
    raise NotImplementedError("TODO LAB-519")


def check():
    fs = frozenset
    rows = ((1, fs({0, 1, 2, 3})), (8, fs({0, 1, 4})), (3, fs({2, 3, 5})),
            (9, fs({4})), (4, fs({5})), (2, fs()))
    assert solve(5, iter(rows)) == (3, 8)
    assert solve(6, iter(rows)) is None
    assert solve(0, iter(())) is None
    assert solve(0, iter(((8, fs({0})), (0, fs({0}))))) == (0,)
    tie = ((7, fs({1, 2})), (3, fs({0, 1})), (4, fs({2})), (1, fs({0})))
    assert solve(2, reversed(tie)) == (1, 7)
    assert solve(2, iter(tie + ((99, fs({0, 1, 2})),))) == (99,)
    assert solve(6, ((i, fs({i % 7})) for i in reversed(range(20000)))) == tuple(range(7))
    for bad in (-1, 3):
        try:
            solve(2, iter(((1, fs({0, 1, 2})), (2, fs({bad})))))
        except ValueError:
            continue
        raise AssertionError("已找到解释后也不能忽略非法档位")
