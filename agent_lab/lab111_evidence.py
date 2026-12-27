"""LAB-111 · 核对模型声称属于同一别名的多条事件。

rows 是本批投影后的日志。claim 中的位置从 1 开始，必须为严格递增的整数，
不能是布尔值，不能越界。codes 与 positions 必须等长且非空。actor 及每个
code 都是非空字符串。在每个指定位置，actor 和 code 都要与声明精确匹配，
字段缺失也判为不支持。允许跳过未引用的行。全部满足返回 True，否则 False。
不得改写日志。这里只确认这批中出现了哪些事件，不能推断事件间有因果关系。
提示　类比 Java 批量请求中数组的配对校验，注意 zip 遇到较短数组的行为。
复盘　如果下一批同样有 U1，为什么不能直接把两批的引用拼起来？
"""

from .privacy import Claim

HOOK = "evidence"


def solve(rows: tuple[dict[str, object], ...], claim: Claim) -> bool:
    raise NotImplementedError("TODO LAB-111")


def check():
    rows = ({"actor": "U2", "code": "X"}, {"actor": "U1", "code": "Y"},
            {"actor": "U2", "code": "Y"}, {"code": "X"}, {"actor": "U2"})
    original = tuple(row.copy() for row in rows)
    assert solve(rows, Claim("U2", ("X", "Y"), (1, 3))) is True
    assert solve(rows, Claim("U1", ("Y",), (2,))) is True
    for codes, positions in (((), ()), (("X", "Y"), (1, 2)), (("X", "X"), (1, 1)),
                             (("Y", "X"), (3, 1)), (("X",), (1, 3)), (("X", "Y"), (1,)),
                             (("X",), (True,)), (("X",), (0,)), (("X",), (6,)),
                             (("X",), (4,)), (("X",), (5,)), (("Y",), (1,))):
        assert solve(rows, Claim("U2", codes, positions)) is False, "证据无效"
    assert solve(({"actor": "", "code": ""},), Claim("", ("",), (1,))) is False
    assert rows == original
