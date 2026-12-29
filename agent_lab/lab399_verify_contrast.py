"""LAB-399 独立复算相反样本

模型声称覆盖判定为 mixed，提交一对 (偏移, 重叠时长) 作为证明。
按顺序第一条必须未达标，第二条必须达标。每个偏移都必须位于 domain
某个闭区间中，声称时长必须等于平移 query 后与 busy 的真实重叠总长。
返回布尔值。证明不必使用全局极值，样本数量不为二直接返回 False。
其余输入可信，时间约定见 397，基点见 398。不能依赖其他题的 solve。

提示：像审查 Go 服务返回的分页游标，格式合法并不代表内容可信。
"""

HOOK = "verify_contrast"


def solve(domain: tuple[tuple[int, int], ...], busy: tuple[tuple[int, int], ...],
          query: tuple[int, int], bp: int, samples: tuple[tuple[int, int], ...]) -> bool:
    raise NotImplementedError("TODO LAB-399")


def check():
    args = (((-3, -1), (2, 3)), ((0, 4), (6, 8)), (2, 6), 7500)
    assert solve(*args, ((2, 2), (-1, 3))) is True
    for pair in ((), ((2, 2),), ((0, 2), (-2, 4)), ((3, 1), (-2, 4)),
                 ((-2, 4), (2, 2)), ((2, 2), (3, 2)), ((2, 2), (-1, 4))):
        assert solve(*args, pair) is False
    assert solve(((0, 1),), ((0, 1), (2, 4)), (0, 3), 7000, ((0, 2), (1, 2))) is False
