"""LAB-134 · 从一份正确草稿生成四份独立反例。

seed 已通过审核，含两个不同的行号、有效指标、整数 amount 和空 cause。
返回四个 Draft 的元组，依次只做一处改动。
1. 交换两条引用。2. 将 cause 设为 restart。3. 将 metric 设为 unknown。
4. 数值偏离原值一个最小单位，正数加一，负数减一，零变为一。
每份反例均保留种子中其余字段。不要串联修改，也不要调用被测审核器。
提示　类比 Java record，看看 dataclasses.replace 适合处理什么问题。
复盘　同时改两处会怎样影响错误码的覆盖率？
"""

from .comparison import Draft

HOOK = "mutants"


def solve(seed: Draft) -> tuple[Draft, ...]:
    raise NotImplementedError("TODO LAB-134")


def check():
    seed = Draft((7, 2), "relative", -63)
    results = solve(seed)
    assert results == (Draft((2, 7), "relative", -63), Draft((7, 2), "relative", -63, "restart"),
                       Draft((7, 2), "unknown", -63), Draft((7, 2), "relative", -64))
    assert seed == Draft((7, 2), "relative", -63)
    for n, expected in ((0, 1), (4, 5)):
        items = solve(Draft((1, 3), "points", n))
        assert items[0] == Draft((3, 1), "points", n)
        assert items[-1] == Draft((1, 3), "points", expected)
        assert len(set(items)) == 4
