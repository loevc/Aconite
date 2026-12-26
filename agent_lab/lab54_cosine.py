"""LAB-54 · 量纲改变时，哪些笔记仍指向相同概念？

返回两个向量的余弦相似度。输入为普通大小的浮点数元组，不要求处理数值溢出。
先检查非空、同维且每个分量均有限，违反时抛 ValueError。合法输入中任一向量
长度为零时按本课程约定返回 0.0。保留负相似度，召回层会自行过滤。
提示　把点积与两个向量的欧氏长度分开计算。想想把一份笔记重复三遍的影响。
复盘　方向接近能否证明两条记录的事实一致？例如服务运行与服务未运行。
"""

from math import isclose

from .retrieval import Vector

HOOK = "cosine"


def solve(left: Vector, right: Vector) -> float:
    raise NotImplementedError("TODO LAB-54")


def check():
    for a, b, expected in (
        ((2., 1.), (6., 3.), 1.), ((1., 0.), (0., 2.), 0.),
        ((2., 0.), (-3., 4.), -0.6), ((0., 0.), (1., 2.), 0.),
        ((1., 2., 2.), (0., 3., 0.), 2 / 3), ((0.,), (0.,), 0.),
    ):
        assert isclose(solve(a, b), expected, abs_tol=1e-9), (a, b)
        assert isclose(solve(b, a), expected, abs_tol=1e-9), "对称性"
    for a, b in (((), ()), ((1.,), (1., 2.)), ((0.,), (float("inf"),)),
                 ((float("nan"),), (1.,)), ((1.,), (float("-inf"),))):
        try:
            solve(a, b)
        except ValueError:
            continue
        raise AssertionError("拒绝无效向量")
