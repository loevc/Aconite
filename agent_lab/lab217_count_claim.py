"""LAB-217 依据不完整清单回答数量问题。

Inventory 中四组互斥且覆盖授权范围。certain 一定写满，excluded 不会，
possible 和 missing 都可能写满也可能不写满。各卷可能性相互独立。
求期限内写满数量的最紧闭区间。关系 at_least、at_most、exactly 分别表示至少、
至多和恰好。所有可行数量均满足时回答 yes，全部不满足回答 no，其他回答 unknown。
返回 Verdict。空清单的数量确定为零。阈值可超过卷数，但必须是非负整数，
拒绝 bool。非法关系或阈值抛 ValueError。不得枚举所有卷状态。

提示：类比 Java 的区间判断。判断恰好时只检查两个端点，可能漏掉什么？
复盘：有一条肯定证据时，缺少其他记录是否妨碍回答“至少一个”？
"""

from .risk_answers import Claim, Inventory, Verdict

HOOK = "count_claim"


def solve(data: Inventory, claim: Claim) -> Verdict:
    raise NotImplementedError("TODO LAB-217")


def check():
    data = Inventory(("b",), ("d",), ("a",), ("e",))
    for relation, n, answer in (("at_least", 1, "yes"), ("at_least", 4, "no"),
                                ("at_most", 3, "yes"), ("at_most", 2, "unknown"),
                                ("exactly", 2, "unknown"), ("exactly", 0, "no"),
                                ("exactly", 3, "unknown"), ("at_most", 10, "yes")):
        assert solve(data, Claim(relation, n)) == Verdict(1, 3, answer)
    empty = Inventory((), (), (), ())
    assert solve(empty, Claim("exactly", 0)) == Verdict(0, 0, "yes")
    for bad in (Claim("all", 1), Claim("at_least", -1), Claim("exactly", True), Claim("at_most", 2.0)):
        try:
            solve(data, bad)
        except ValueError:
            continue
        raise AssertionError("非法数量问题")
