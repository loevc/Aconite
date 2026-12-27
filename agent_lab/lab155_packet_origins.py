"""LAB-155 · 给恢复后的工具证据标记来源。

merged 是 LAB-153 交付的非空或空数据包元组，同一次调用，按序号严格
递增，序号不一定连续。live、stored 是已校验的原始通道与档案副本，
允许乱序和重复。两者只包含 merged 中的包，但可能缺少某条记录的来源。
每包按出现渠道标记 live、archive 或 both。若某包两边都没有，抛 ValueError。
按序号顺序返回 (开始序号, 排他结束序号, 标记) 组成的元组。相同标记
且序号连续的相邻包应合并为极大区间。不能跨越序号缺口或按文本去重。
提示　类比 Java 审计记录，区分一个来源的两份副本和两个来源各一份。
复盘　both 能说明两个独立工具得到了相同诊断结论吗？
"""

from .multiplex import Packet

HOOK = "packet_origins"
Packets = tuple[Packet, ...]


def solve(merged: Packets, live: Packets, stored: Packets) -> tuple[tuple[int, int, str], ...]:
    raise NotImplementedError("TODO LAB-155")


def check():
    a, b, c, d, e, f = (Packet("x", i, "data", "same") for i in (0, 1, 3, 4, 5, 6))
    assert solve((), (), ()) == ()
    assert solve((a, b), (), (b, b, a)) == ((0, 2, "archive"),)
    assert solve((a, b, c, d, e, f), (e, a, c, b, d, a), (f, d, e, d)) == (
        (0, 2, "live"), (3, 4, "live"), (4, 6, "both"), (6, 7, "archive"))
    assert solve((a, b, c), (a, b, c), (b,)) == (
        (0, 1, "live"), (1, 2, "both"), (3, 4, "live"))
    try:
        solve((a, b, c), (a,), (c,))
    except ValueError:
        return
    raise AssertionError("不能为来源缺失的包推测渠道")
