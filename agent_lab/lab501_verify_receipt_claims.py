"""LAB-501 换榜记录为空，Agent 能断言榜首金额没变吗？

核验模型给出的结构化断言。diagnosis 是 LAB-500 的可信输出或 None。
非空时格式为 (版本, (首批, 末批, 净超支), (单项榜单, 榜外超支,
节省额), 换榜记录)。榜单项为 (编号, 代次, 净额)。换榜记录仅列出
身份变化的 (排除批号, 新榜首项)，新榜首项为 None 表示无正净额块。

claims 每项为 (版本, 排除批号, 榜首身份, 金额)。排除批号为 None
表示原区间。身份是 (编号, 代次) 或 None，后者断言不存在榜首。
金额为 None 表示只问身份，否则同时断言金额。无榜首断言不带金额。

按原顺序返回裁决字符串元组。无诊断、版本不同或排除批号不在闭区间
时为 unknown。身份不符为 contradicted。身份相符且未问金额为
supported。问金额时，若有明确金额则按相等与否返回 supported 或
contradicted。排除区间内一批却未换榜时只知道身份，金额一律
unknown。仅按报告明示字段核验，不反推明细。无需完成 LAB-500。

提示　类比 Go 的 map 查询，区分键不存在和键存在但值为 nil。
复盘　为什么把 unknown 一律说成“错误”也会误导工单读者？
"""

HOOK = "verify_receipt_claims"
Identity = tuple[int, int]
Claim = tuple[int, int | None, Identity | None, int | None]


def solve(diagnosis: tuple | None, claims: tuple[Claim, ...]) -> tuple[str, ...]:
    raise NotImplementedError("TODO LAB-501")


def check():
    a, b = (4, 2), (4, 3)
    report = (9, (0, 2, 8), (((4, 2, 10),), 3, 5), ((0, None), (2, (4, 3, 6))))
    claims = ((9, None, a, 10), (9, None, a, 8), (9, None, None, None),
              (9, 0, None, None), (9, 0, a, None), (9, 1, a, None),
              (9, 1, a, 10), (9, 1, b, 10), (9, 2, b, 6), (9, 2, b, 3),
              (8, 2, a, None), (9, 3, a, None), (9, 0, None, None))
    assert solve(report, ()) == ()
    assert solve(None, claims) == ("unknown",) * len(claims)
    assert solve(report, claims) == (
        "supported", "contradicted", "contradicted", "supported", "contradicted",
        "supported", "unknown", "contradicted", "supported", "contradicted",
        "unknown", "unknown", "supported")
    stable = (9, (1, 2, 10), (((4, 2, 10),), 0, 0), ())
    assert solve(stable, ((9, 1, a, 10), (9, 2, None, None))) == ("unknown", "contradicted")
