"""LAB-413 哪些采样概率得到了足够多的副本支持？

一次只读查询针对一个实例、一个配置版本。allowed 是已知概率闭区间。
reports 每行为 (已认证副本编号, 下限, 上限)，代表该副本支持的闭区间。
所有端点都是 (0, 1] 内的 Fraction，区间合法。required 为正整数。
同一副本的相同回执只算一票。若它提交了不同区间，整批排除该副本，
即使两个区间裁剪到 allowed 后相同也要排除。副本之间相互独立。

仅保留 allowed 内至少有 required 个不同有效副本支持的概率。
返回按下限升序的极大闭区间元组。共享端点的区间合并，孤立点用
(p, p) 表示。支持不足返回 ()，不能把它当作所有概率均可采信。
要求 O(n log n) 时间，不离散化概率、不使用浮点近似。本题可独立完成。

提示　类比 Go 服务批量消费乱序回执。先确认哪些副本可以计票，再画数轴。
在一个坐标上有区间开始也有区间结束时，该点和它右侧的票数是否相同？
复盘　只保存最左和最右端点，会让 Agent 接受哪些没有足够支持的配置？
"""

from fractions import Fraction

HOOK = "supported_sampling_ranges"


def solve(allowed: tuple[Fraction, Fraction],
          reports: tuple[tuple[str, Fraction, Fraction], ...],
          required: int) -> tuple[tuple[Fraction, Fraction], ...]:
    raise NotImplementedError("TODO LAB-413")


def check():
    a, b, c, d = (Fraction(i, 4) for i in range(1, 5))
    left, right, wide = ("l", a, b), ("r", b, d), ("w", a, d)
    assert solve((a, d), (), 1) == ()
    assert solve((a, d), (left, left), 2) == ()
    assert solve((a, d), (right, left), 2) == ((b, b),)
    assert solve((a, d), (wide, right, left), 2) == ((a, d),)
    assert solve((b, c), (wide, right), 2) == ((b, c),)
    assert solve((c, d), (left,), 1) == ()
    conflict = (wide, right, ("w", b, d), wide)
    assert solve((b, d), conflict, 2) == solve((b, d), conflict[::-1], 2) == ()
    near = b + Fraction(1, 10**20)
    reports = (left, wide, ("x", near, c), ("y", d, d))
    assert solve((a, d), reports, 2) == ((a, b), (near, c), (d, d))
    assert solve((b, b), (left, right, wide), 3) == ((b, b),)
