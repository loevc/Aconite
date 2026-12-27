"""LAB-216 用户问哪些卷会在期限内写满，缺少回包的卷放在哪里？

scope 是当前用户获准查询的卷名，已去重。levels 是按卷名索引的风险等级。
只处理范围内的卷，其他键及其值一律忽略。组内按名字典序排列，返回 Inventory。
certain 对应 urgent，possible 对应 watch，missing 包括 unknown 和没有键的卷，
excluded 包括 buffer 和 clear（仅排除本次告警期限内写满）。范围内未知等级抛 ValueError。
输入只读。允许空范围。

提示：类比 Java 的左连接，先确定用户问了哪些卷，再检查哪些卷有读数。
复盘：为什么“有证据表明可能写满”和“没有拿到数据”值得分开告诉用户？
"""

from .risk_answers import Inventory

HOOK = "risk_inventory"


def solve(scope: tuple[str, ...], levels: dict[str, str]) -> Inventory:
    raise NotImplementedError("TODO LAB-216")


def check():
    levels = {"a": "urgent", "b": "watch", "c": "clear", "d": "unknown",
              "e": "buffer", "g": "urgent", "x": "bad"}
    result = solve(("g", "f", "e", "d", "c", "b", "a"), levels)
    assert result == Inventory(("a", "g"), ("b",), ("d", "f"), ("c", "e"))
    assert solve((), levels) == Inventory((), (), (), ())
    assert solve(("f",), levels) == Inventory((), (), ("f",), ())
    try:
        solve(("x",), levels)
    except ValueError:
        return
    raise AssertionError("范围内的未知等级应拒绝")
