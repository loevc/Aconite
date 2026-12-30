"""LAB-502 多条断言缺少排除某批后的金额，怎样用一次只读查询补证？

diagnosis 为 None 或 (版本, (首批, 末批, 净超支), (单项榜单,
榜外超支, 节省额), 换榜记录)。榜单首项为 (编号, 代次, 全区间净额)。
换榜记录为 (排除批号, 新榜首项或 None) 的元组。claims 每项为
(版本, 排除批号或 None, 榜首身份或 None, 金额或 None)。verdicts 是
LAB-501 给出的等长裁决元组。无需完成 LAB-501。

只补查 unknown 中与报告同版、排除批号落在闭区间内、未换榜、询问
原榜首 (编号, 代次) 具体金额的断言。按首次出现顺序去重批号。
有候选时只调用一次 fetch(版本, 原榜首身份, 批号元组)，否则不查。

返回包为 (响应版本, 已查完的批号元组, 非零明细元组)。明细每项为
(批号, 该批对原榜首的净贡献)，贡献可负。异版响应整包忽略。同版
响应中，已查完的批号必须唯一且属于请求，明细批号必须唯一且已查完。
明细不得显式列出零贡献。
违反约定抛 ValueError。已查完但无明细表示贡献为零，未查完仍未知。

从全区间净额扣除该批贡献，核验所有对应断言，金额相同改为 supported，
否则改为 contradicted。按原顺序返回裁决元组，其他裁决保持不变。
提示　类比 Go 批量查询中的稀疏结果。复盘　为什么不能把所有缺行都
当成零？若被排除的批次曾节省成本，剩余净额会怎样变化？
"""

from collections.abc import Callable

HOOK = "refine_receipt_claims"
Claim = tuple[int, int | None, tuple[int, int] | None, int | None]


def solve(diagnosis: tuple | None, claims: tuple[Claim, ...], verdicts: tuple[str, ...],
          fetch: Callable) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-502")


def check():
    from unittest.mock import Mock

    a = (4, 2)
    report = (8, (0, 3, 10), (((4, 2, 10),), 0, 0), ())
    claims = ((8, 2, a, 13), (7, 2, a, 13), (8, 0, a, 10), (8, 2, a, 10),
              (8, 1, a, 10), (8, 4, a, 10), (8, None, a, 10), (8, 3, a, 6))
    u, s, c = "unknown", "supported", "contradicted"
    prior = (u, u, u, u, u, u, s, u)
    fetch = Mock(return_value=(8, (0, 3, 2), ((3, 4), (2, -3))))
    assert solve(report, claims, prior, fetch) == (s, u, s, c, u, u, s, s)
    fetch.assert_called_once_with(8, a, (2, 0, 1, 3))
    fetch.reset_mock()
    assert solve(None, claims, (u,) * 8, fetch) == (u,) * 8
    assert solve(report, claims[5:7], prior[5:7], fetch) == (u, s)
    fetch.assert_not_called()
    assert solve(report, claims, prior, lambda *_: (9, (2,), ((2, -3),))) == prior
    for done, items in (((4,), ()), ((2, 2), ()), ((0,), ((1, 3),)),
                        ((2,), ((2, 0),)), ((2,), ((2, 1), (2, 1)))):
        try:
            solve(report, claims, prior, Mock(return_value=(8, done, items)))
        except ValueError:
            continue
        raise AssertionError("不能使用范围不符或重复的响应")
