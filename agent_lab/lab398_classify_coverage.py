"""LAB-398 区分必然与可能覆盖

bounds 是 LAB-397 结果，duration 为执行总毫秒数。目标为拥堵覆盖比例
至少达到 required_bp 个基点，10000 表示 100%。返回所有偏移都达标的
"always"、都不达标的 "never"、其余 "mixed"。无可行域返回 "conflict"。
先校验 duration 为正、基点在 [0,10000]，若有边界则要求
0 <= 最短 <= 最长 <= duration。违规抛 ValueError。输入均为整数。

提示：想想 Java 中 long 转 double 的精度损失，避免对比舍入后的百分比。
"""

HOOK = "classify_coverage"


def solve(bounds: tuple[int, int, int, int] | None, duration: int, required_bp: int) -> str:
    raise NotImplementedError("TODO LAB-398")


def check():
    a = (2, 2, 4, -2)
    assert solve(a, 4, 5000) == "always"
    assert solve(a, 4, 10000) == "mixed"
    assert solve(None, 4, 0) == "conflict"
    assert solve((0, 0, 0, 0), 4, 0) == "always"
    n = 10**20
    assert solve((0, 0, n - 1, 1), n, 10000) == "never"
    for args in ((a, 3, 0), (None, 0, 0), (a, 4, 10001), ((3, 0, 2, 1), 5, 1)):
        try:
            solve(*args)
        except ValueError:
            continue
        raise AssertionError("检查时长、基点和上下界")
