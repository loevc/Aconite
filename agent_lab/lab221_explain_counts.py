"""LAB-221 让 Agent 用可重放的路径回答数量问题。

paths 的键是全部可达数量，允许有空档。claim.relation 只接受 at_least（>=）、
at_most（<=）、exactly（==）。count 必须为非负 int，排除 bool。
即使没有路径，非法问题也先抛 ValueError。输入只读。

全部可达数量满足条件时答 yes，全部违反时答 no，两者都有答 unknown，
没有可行计划答 infeasible。supports 取满足条件的最小键，refutes 取违反条件的
最小键，各自不存在时填 None。运行器根据键取回并重放路径。

提示：像 Go 的 map 查找一样，注意区分零值和缺失。
复盘：有人建议沿用 LAB-217 的上下界判断，哪个例子能检验这个建议？
"""

from .risk_answers import Claim
from .write_quota import Finding, Paths

HOOK = "explain_counts"


def solve(paths: Paths, claim: Claim) -> Finding:
    raise NotImplementedError("TODO LAB-221")


def check():
    gap = {2: ("copy",), 0: ("skip",)}
    assert solve(gap.copy(), Claim("exactly", 1)) == Finding("no", None, 0)
    assert solve(gap.copy(), Claim("at_least", 1)) == Finding("unknown", 2, 0)
    assert solve(gap.copy(), Claim("at_most", 2)) == Finding("yes", 0, None)
    assert solve(gap.copy(), Claim("at_most", 0)) == Finding("unknown", 0, 2)
    assert solve({2: ("copy",)}, Claim("exactly", 2)) == Finding("yes", 2, None)
    assert solve({}, Claim("at_least", 0)) == Finding("infeasible", None, None)
    for bad in (Claim("equal", 1), Claim("exactly", True), Claim("at_most", -1), Claim("at_least", 1.0)):
        try:
            solve({}, bad)
        except ValueError:
            continue
        raise AssertionError("无可行计划时仍需校验问题")
